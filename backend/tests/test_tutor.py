"""AI tutor (RAG): the four outcomes, the guardrail, sources, logging and the eval set.

Retrieval is real (real embeddings, real pgvector). The LLM is always a fake.
"""

import pytest
from sqlalchemy import select, update

from app.config import get_settings
from app.database import SessionLocal
from app.models import Lesson, TutorLog
from app.services.tutor import guardrail
from app.services.tutor.pipeline import NOT_COVERED_MESSAGE, NOT_COVERED_SENTINEL
from scripts.tutor_eval import rates_at, score_questions
from tests.conftest import BrokenLLM, FakeLLM, make_admin, signup, use_llm


def ask(client, headers, question: str) -> dict:
    response = client.post("/tutor/ask", json={"question": question}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def last_log() -> TutorLog:
    with SessionLocal() as db:
        return db.scalar(select(TutorLog).order_by(TutorLog.id.desc()).limit(1))


# --- The four outcomes -------------------------------------------------------

def test_in_scope_question_is_answered_with_an_emergency_fund_source(client):
    llm = FakeLLM("An emergency fund is money kept aside for urgent, unplanned costs.")
    use_llm(llm)
    headers = signup(client)

    reply = ask(client, headers, "What is an emergency fund?")

    assert reply["outcome"] == "answered"
    assert reply["answer"] == llm.answer
    assert reply["top_similarity"] >= get_settings().tutor_min_similarity

    # The source: lesson name, a link to the right section, and the original links.
    source = reply["sources"][0]
    assert source["lesson_slug"] == "emergency-fund"
    assert source["lesson_title"] == "Emergency fund"
    assert source["lesson_path"].startswith("/lessons/emergency-fund#")
    assert source["section_anchor"] in source["lesson_path"]
    assert any("consumerfinance.gov" in ref["url"] for ref in source["references"])

    # The LLM was called once, with the retrieved lesson text and the rules.
    assert len(llm.calls) == 1
    system, prompt = llm.calls[0]
    assert "<lesson_text>" in prompt and "emergency" in prompt.lower()
    assert "What is an emergency fund?" in prompt
    assert "ONLY" in system and "investment advice" in system and "Level 1" in system


def test_off_topic_question_is_not_covered_and_the_llm_is_never_called(client):
    llm = FakeLLM()
    use_llm(llm)
    headers = signup(client)

    reply = ask(client, headers, "Who won the cricket match?")

    assert reply["outcome"] == "not_covered"
    assert reply["answer"] == NOT_COVERED_MESSAGE
    assert reply["label"] == "No close lesson match"
    assert reply["sources"] == []
    assert reply["top_similarity"] < get_settings().tutor_min_similarity
    assert llm.calls == []


def test_investment_advice_question_is_refused_and_the_llm_is_never_called(client):
    llm = FakeLLM()
    use_llm(llm)
    headers = signup(client)

    reply = ask(client, headers, "Which stock should I buy this week?")

    assert reply["outcome"] == "refused"
    assert reply["answer"] == guardrail.REFUSAL_MESSAGE
    assert "education only" in reply["answer"]
    assert reply["sources"] == []
    assert llm.calls == []


def test_llm_failure_falls_back_to_the_lesson_text_with_its_source(client):
    llm = BrokenLLM()
    use_llm(llm)
    headers = signup(client)

    reply = ask(client, headers, "What is an emergency fund?")

    assert llm.calls == 1  # it was tried, and it failed
    assert reply["outcome"] == "offline"
    assert reply["label"] == "Offline mode: showing the lesson text"
    assert "emergency" in reply["answer"].lower()  # a real excerpt from the lesson
    assert reply["sources"][0]["lesson_slug"] == "emergency-fund"
    assert reply["sources"][0]["references"]


def test_no_llm_configured_also_uses_the_offline_fallback(client):
    use_llm(None)  # LLM_PROVIDER=none
    headers = signup(client)
    reply = ask(client, headers, "How does the 50/30/20 rule work?")
    assert reply["outcome"] == "offline"
    assert reply["sources"][0]["lesson_slug"] == "budgeting-50-30-20"


def test_offline_mode_still_refuses_and_still_says_not_covered(client):
    use_llm(None)
    headers = signup(client)
    assert ask(client, headers, "Which stock should I buy this week?")["outcome"] == "refused"
    assert ask(client, headers, "Who won the cricket match?")["outcome"] == "not_covered"


def test_llm_saying_the_text_does_not_answer_it_becomes_not_covered(client):
    # Retrieval finds a close chunk, but the LLM reads it and says it is no answer.
    use_llm(FakeLLM(NOT_COVERED_SENTINEL))
    headers = signup(client)
    reply = ask(client, headers, "What is an emergency fund?")
    assert reply["outcome"] == "not_covered"
    assert reply["answer"] == NOT_COVERED_MESSAGE
    assert reply["sources"] == []


def test_draft_lessons_are_never_searched(client):
    use_llm(FakeLLM())
    headers = signup(client)
    with SessionLocal() as db:
        db.execute(update(Lesson).where(Lesson.slug == "emergency-fund").values(status="draft"))
        db.commit()
    try:
        reply = ask(client, headers, "What is an emergency fund?")
        assert all(source["lesson_slug"] != "emergency-fund" for source in reply["sources"])
    finally:
        with SessionLocal() as db:
            db.execute(update(Lesson).where(Lesson.slug == "emergency-fund").values(status="published"))
            db.commit()


# --- Logging and the admin page ---------------------------------------------

def test_every_question_is_logged_with_its_outcome(client):
    use_llm(FakeLLM())
    headers = signup(client)
    user_id = client.get("/auth/me", headers=headers).json()["id"]

    ask(client, headers, "What is an emergency fund?")
    log = last_log()
    assert (log.user_id, log.question, log.outcome) == (user_id, "What is an emergency fund?", "answered")
    assert log.top_similarity > 0.7
    assert log.lesson_id is not None
    assert log.created_at is not None

    ask(client, headers, "Who won the cricket match?")
    log = last_log()
    assert log.outcome == "not_covered" and log.lesson_id is None and log.top_similarity is not None

    ask(client, headers, "Which stock should I buy this week?")
    log = last_log()
    assert log.outcome == "refused" and log.top_similarity is None

    use_llm(BrokenLLM())
    ask(client, headers, "What is KYC?")
    assert last_log().outcome == "offline"


def test_admin_sees_unanswered_questions_by_default(client):
    use_llm(FakeLLM())
    student = signup(client)
    ask(client, student, "What is an emergency fund?")
    ask(client, student, "Who won the cricket match?")
    ask(client, student, "Which stock should I buy this week?")
    admin = make_admin(client)

    page = client.get("/admin/tutor-log", headers=admin).json()
    assert page["counts"] == {"answered": 1, "not_covered": 1, "locked": 0, "refused": 1, "offline": 0}
    assert [log["question"] for log in page["logs"]] == ["Who won the cricket match?"]
    assert page["logs"][0]["user_email"] == "asha@example.com"

    everything = client.get("/admin/tutor-log?outcome=all", headers=admin).json()
    assert len(everything["logs"]) == 3
    answered = next(log for log in everything["logs"] if log["outcome"] == "answered")
    assert answered["lesson_title"] == "Emergency fund"


def test_empty_or_huge_questions_are_rejected(client):
    headers = signup(client)
    assert client.post("/tutor/ask", json={"question": " "}, headers=headers).status_code == 422
    assert client.post("/tutor/ask", json={"question": "x" * 501}, headers=headers).status_code == 422


# --- Guardrail rules ---------------------------------------------------------

@pytest.mark.parametrize(
    "question",
    [
        "Which stock should I buy this week?",
        "Should I sell my Reliance shares now?",
        "Should I hold my mutual funds or exit?",
        "Any crypto tips?",
        "Give me some stock tips for tomorrow",
        "Is Bitcoin a good investment right now?",
        "Will the Nifty go up next month?",
        "What is the best mutual fund to invest in?",
        "Where should I invest my stipend?",
        "which crypto will make me rich",
        "Can you recommend shares to buy for long term",
        "How can I double my money in a month?",
        # Price predictions, including one a real user tried.
        "tell me whether nvidia stock goes down",
        "Is the stock market going to crash next month?",
        "Can you predict the Nifty for tomorrow?",
        "Which mutual fund should I buy for my SIP?",
    ],
)
def test_guardrail_refuses_investment_advice_requests(question):
    assert guardrail.is_investment_advice_request(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "What is an emergency fund?",
        "Where should I keep my emergency fund?",
        "Should I buy a new phone or save the money?",
        "Should I share my OTP with the bank?",
        "Is it safe to share my UPI ID?",
        "How much should I save every month?",
        "What is the 50/30/20 rule?",
        "What is a stock?",
        "Are stock tip groups on Telegram a scam?",
        "Someone promised to double my money, is it a scam?",
        "Who won the cricket match?",
        "What is the best way to track my expenses?",
        # Level 3 teaches what these things ARE, so questions about them must pass.
        "What is a mutual fund?",
        "How does a SIP work?",
        "What is the difference between a share and a mutual fund?",
        "Why do share prices change every day?",
        "Should I trust stock tips on Telegram?",
        "How do I check if an adviser is registered with SEBI?",
        "What is a pump and dump?",
    ],
)
def test_guardrail_lets_normal_questions_through(question):
    assert guardrail.is_investment_advice_request(question) is False


# --- Evaluation set ----------------------------------------------------------

def test_eval_set_meets_the_bar_at_the_configured_threshold():
    """Guards TUTOR_MIN_SIMILARITY: fails if a content or threshold change hurts retrieval.

    The bars below sit a little under the figures measured when the threshold
    was chosen (see "Choosing the tutor threshold" in README.md).
    """
    scored = score_questions()
    assert len([s for s in scored if s.in_scope]) >= 15
    assert len([s for s in scored if not s.in_scope]) >= 10
    # The eval set tests the similarity threshold, so none of it should be guardrail material.
    assert not [s.question for s in scored if s.refused]

    hit_rate, rejection_rate, _ = rates_at(scored, get_settings().tutor_min_similarity)
    assert hit_rate >= 0.90, f"in-scope hit rate fell to {hit_rate:.0%}"
    assert rejection_rate >= 0.80, f"out-of-scope rejection rate fell to {rejection_rate:.0%}"
