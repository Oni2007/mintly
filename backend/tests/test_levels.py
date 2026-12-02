"""Levels 2 and 3: locked on the server, unlocked by quizzes, and the tutor respects it."""

from sqlalchemy import select

from app.database import SessionLocal
from app.models import LevelUnlock, TutorLog
from app.services.lessons.content import get_content
from tests.conftest import FakeLLM, signup, use_llm


def _pass_level_quiz(client, headers, level: int) -> dict:
    """Submit the level quiz with every answer correct."""
    questions = get_content().level_quizzes[level].questions
    response = client.post(f"/quiz/level/{level}", json={"answers": [q.correct for q in questions]}, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _fail_level_quiz(client, headers, level: int) -> dict:
    questions = get_content().level_quizzes[level].questions
    wrong = [(q.correct + 1) % 4 for q in questions]
    return client.post(f"/quiz/level/{level}", json={"answers": wrong}, headers=headers).json()


# --- The course has three built levels ---------------------------------------

def test_all_three_levels_have_lessons_and_a_quiz():
    content = get_content()
    assert [len(content.lessons_for_level(level)) for level in (1, 2, 3)] == [5, 5, 6]
    assert sorted(content.level_quizzes) == [1, 2, 3]
    for level in (1, 2, 3):
        quiz = content.level_quizzes[level]
        assert len(quiz.questions) == 10
        # Every level-quiz question points at a real lesson of that level.
        slugs = {lesson.slug for lesson in content.lessons_for_level(level)}
        assert {question.topic for question in quiz.questions} <= slugs


def test_every_lesson_has_terms_sources_a_worked_example_and_a_quiz():
    for lesson in get_content().lessons.values():
        assert lesson.status == "published"
        assert len(lesson.key_terms) >= 4, lesson.slug
        assert all(source["url"].startswith("https://") for source in lesson.sources), lesson.slug
        assert any(section.anchor == "worked-example" for section in lesson.sections), lesson.slug
        assert 3 <= len(lesson.quiz) <= 5, lesson.slug


# --- Locks are enforced by the API, not just hidden in the browser -----------

def test_a_new_student_cannot_open_a_level_2_lesson_by_typing_its_address(client):
    headers = signup(client)
    response = client.get("/lessons/credit-scores", headers=headers)
    assert response.status_code == 403
    assert "Level 2 is locked" in response.json()["detail"]


def test_locked_levels_refuse_their_quizzes_too(client):
    headers = signup(client)
    assert client.get("/quiz/level/2", headers=headers).status_code == 403
    assert client.post("/quiz/level/2", json={"answers": [0] * 10}, headers=headers).status_code == 403
    assert client.post("/quiz/lesson/credit-scores", json={"answers": [0] * 4}, headers=headers).status_code == 403
    assert client.get("/quiz/level/3", headers=headers).status_code == 403


def test_the_level_map_shows_locked_lessons_by_title_only(client):
    headers = signup(client)
    levels = client.get("/levels", headers=headers).json()
    assert [level["unlocked"] for level in levels] == [True, False, False]
    assert all(level["built"] for level in levels)
    assert [lesson["title"] for lesson in levels[1]["lessons"]][0] == "Credit scores"
    assert all(lesson["minutes"] >= 1 for level in levels for lesson in level["lessons"])


def test_passing_each_level_quiz_opens_the_next_level(client):
    headers = signup(client)

    first = _pass_level_quiz(client, headers, 1)
    assert first["unlocked_level"] == 2 and first["newly_unlocked"] is True and first["course_completed"] is False
    assert client.get("/lessons/credit-scores", headers=headers).status_code == 200
    assert client.get("/lessons/sip", headers=headers).status_code == 403  # Level 3 is still locked

    second = _pass_level_quiz(client, headers, 2)
    assert second["unlocked_level"] == 3
    assert client.get("/lessons/sip", headers=headers).status_code == 200

    assert client.get("/auth/me", headers=headers).json()["current_level"] == 3


def test_passing_the_last_level_completes_the_course_and_unlocks_nothing_more(client):
    headers = signup(client)
    for level in (1, 2):
        _pass_level_quiz(client, headers, level)

    last = _pass_level_quiz(client, headers, 3)
    assert last["passed"] is True
    assert last["course_completed"] is True
    assert last["unlocked_level"] is None

    with SessionLocal() as db:
        assert sorted(db.scalars(select(LevelUnlock.level))) == [1, 2, 3]  # no phantom Level 4

    dashboard = client.get("/dashboard", headers=headers).json()
    assert dashboard["next_step"]["kind"] == "done"


def test_dashboard_points_to_the_next_level_after_a_pass(client):
    headers = signup(client)
    assert client.get("/dashboard", headers=headers).json()["next_step"]["path"] == "/lessons/income-and-expenses"

    _pass_level_quiz(client, headers, 1)
    dashboard = client.get("/dashboard", headers=headers).json()
    assert dashboard["current_level"] == 2
    assert dashboard["level_title"] == "Money management"
    assert dashboard["next_step"]["path"] == "/lessons/credit-scores"
    assert [level["unlocked"] for level in dashboard["levels"]] == [True, True, False]
    assert dashboard["levels"][0]["quiz_passed"] is True


# --- The answer key is withheld until the quiz is passed ---------------------

def test_a_failed_level_quiz_does_not_reveal_the_correct_answers(client):
    headers = signup(client)
    failed = _fail_level_quiz(client, headers, 1)
    assert failed["passed"] is False
    assert failed["answers_shown"] is False
    assert all(result["correct_answer"] is None for result in failed["results"])
    assert all(result["explanation"] == "" for result in failed["results"])
    # The student still learns which questions were wrong and what to revise.
    assert [result["is_correct"] for result in failed["results"]] == [False] * 10
    assert len(failed["revise"]) == 5


def test_a_passed_level_quiz_shows_the_answers_and_explanations(client):
    headers = signup(client)
    passed = _pass_level_quiz(client, headers, 1)
    assert passed["answers_shown"] is True
    assert all(result["correct_answer"] is not None for result in passed["results"])
    assert all(result["explanation"] for result in passed["results"])


# --- The tutor respects locked levels ----------------------------------------

def test_tutor_says_where_a_locked_answer_lives_without_giving_it(client):
    llm = FakeLLM()
    use_llm(llm)
    headers = signup(client)

    reply = client.post("/tutor/ask", json={"question": "What is a credit score?"}, headers=headers).json()

    assert reply["outcome"] == "locked"
    assert reply["locked_level"] == 2
    assert "Level 2" in reply["answer"] and "Credit scores" in reply["answer"]
    assert reply["sources"] == []          # no link into a lesson the student cannot open
    assert llm.calls == []                 # and no LLM call

    with SessionLocal() as db:
        log = db.scalar(select(TutorLog).order_by(TutorLog.id.desc()).limit(1))
    assert log.outcome == "locked" and log.lesson_id is not None


def test_tutor_answers_from_level_2_once_it_is_unlocked(client):
    use_llm(FakeLLM("A credit score is a number from 300 to 900."))
    headers = signup(client)
    _pass_level_quiz(client, headers, 1)

    reply = client.post("/tutor/ask", json={"question": "What is a credit score?"}, headers=headers).json()

    assert reply["outcome"] == "answered"
    assert reply["sources"][0]["lesson_slug"] == "credit-scores"
    assert reply["locked_level"] is None


def test_tutor_never_uses_locked_chunks_as_context(client):
    """Even when a Level 1 chunk matches best, later chunks from locked levels must be dropped."""
    llm = FakeLLM()
    use_llm(llm)
    headers = signup(client)

    reply = client.post("/tutor/ask", json={"question": "What is an emergency fund?"}, headers=headers).json()

    assert reply["outcome"] == "answered"
    level_one = {lesson.slug for lesson in get_content().lessons_for_level(1)}
    assert {source["lesson_slug"] for source in reply["sources"]} <= level_one
    _, prompt = llm.calls[0]
    assert "Lesson: Stocks and funds" not in prompt and "Lesson: Goal planning" not in prompt
