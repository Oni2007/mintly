"""Quiz engine: scoring, the 70% unlock rule, lesson completion and placement."""

from dataclasses import replace

import pytest

from app.main import app
from app.services import quiz_engine
from app.services.lessons.content import Question, Quiz, get_content
from tests.conftest import signup


def _question(correct: int, topic: str = "") -> Question:
    return Question(question="?", options=["a", "b", "c", "d"], correct=correct, explanation="because", topic=topic)


def _level_two_unlocked(client, headers) -> bool:
    levels = client.get("/levels", headers=headers).json()
    return next(level for level in levels if level["level"] == 2)["unlocked"]


def _answers_with(correct_count: int, questions: list[Question]) -> list[int]:
    """Right answers for the first `correct_count` questions, wrong for the rest."""
    return [
        q.correct if index < correct_count else (q.correct + 1) % 4
        for index, q in enumerate(questions)
    ]


# --- Scoring (pure functions) -----------------------------------------------

def test_grade_counts_correct_answers_and_gives_a_percentage():
    questions = [_question(0), _question(1), _question(2), _question(3)]
    result = quiz_engine.grade(questions, [0, 1, 0, None])
    assert result.correct_count == 2
    assert result.total == 4
    assert result.score_pct == 50.0
    assert [r.is_correct for r in result.results] == [True, True, False, False]


def test_a_skipped_question_is_wrong_not_an_error():
    result = quiz_engine.grade([_question(0)], [None])
    assert result.score_pct == 0.0


def test_grade_rejects_the_wrong_number_of_answers():
    with pytest.raises(ValueError):
        quiz_engine.grade([_question(0), _question(1)], [0])


@pytest.mark.parametrize(
    "score_pct, unlocks",
    [(0, False), (60, False), (69, False), (69.99, False), (70, True), (70.01, True), (100, True)],
)
def test_unlock_rule_is_70_percent_or_higher(score_pct, unlocks):
    assert quiz_engine.passes_level_quiz(score_pct) is unlocks


# --- Level quiz through the API ---------------------------------------------

def test_real_level_quiz_6_of_10_does_not_unlock_but_7_of_10_does(client):
    headers = signup(client)
    questions = get_content().level_quizzes[1].questions
    assert len(questions) == 10

    failed = client.post("/quiz/level/1", json={"answers": _answers_with(6, questions)}, headers=headers).json()
    assert failed["score_pct"] == 60.0
    assert failed["passed"] is False
    assert failed["unlocked_level"] is None
    assert _level_two_unlocked(client, headers) is False

    passed = client.post("/quiz/level/1", json={"answers": _answers_with(7, questions)}, headers=headers).json()
    assert passed["score_pct"] == 70.0
    assert passed["passed"] is True
    assert passed["unlocked_level"] == 2
    assert passed["newly_unlocked"] is True
    assert _level_two_unlocked(client, headers) is True


def test_69_percent_does_not_unlock_level_2_and_70_percent_does(client):
    """Uses a 100-question quiz so that exactly 69% and exactly 70% are possible."""
    hundred = Quiz(title="Big quiz", description="", questions=[_question(i % 4) for i in range(100)])
    app.dependency_overrides[get_content] = lambda: replace(get_content(), level_quizzes={1: hundred})
    headers = signup(client)

    at_69 = client.post("/quiz/level/1", json={"answers": _answers_with(69, hundred.questions)}, headers=headers).json()
    assert at_69["score_pct"] == 69.0
    assert at_69["passed"] is False
    assert _level_two_unlocked(client, headers) is False

    at_70 = client.post("/quiz/level/1", json={"answers": _answers_with(70, hundred.questions)}, headers=headers).json()
    assert at_70["score_pct"] == 70.0
    assert at_70["passed"] is True
    assert _level_two_unlocked(client, headers) is True


def test_level_2_stays_unlocked_after_a_later_low_score(client):
    headers = signup(client)
    questions = get_content().level_quizzes[1].questions
    client.post("/quiz/level/1", json={"answers": _answers_with(10, questions)}, headers=headers)
    retry = client.post("/quiz/level/1", json={"answers": _answers_with(2, questions)}, headers=headers).json()
    assert retry["passed"] is False
    assert _level_two_unlocked(client, headers) is True


def test_every_attempt_and_score_is_stored(client):
    headers = signup(client)
    questions = get_content().level_quizzes[1].questions
    client.post("/quiz/level/1", json={"answers": _answers_with(6, questions)}, headers=headers)
    client.post("/quiz/level/1", json={"answers": _answers_with(9, questions)}, headers=headers)

    attempts = client.get("/quiz/attempts", headers=headers).json()
    assert [a["score_pct"] for a in attempts] == [90.0, 60.0]  # newest first
    assert {a["quiz_type"] for a in attempts} == {"level"}
    assert {a["ref_id"] for a in attempts} == {"level-1"}

    levels = client.get("/levels", headers=headers).json()
    assert levels[0]["quiz_best_score"] == 90.0
    assert levels[0]["quiz_passed"] is True


def test_one_students_unlock_does_not_unlock_another_student(client):
    asha = signup(client, "asha@example.com")
    bala = signup(client, "bala@example.com")
    questions = get_content().level_quizzes[1].questions
    client.post("/quiz/level/1", json={"answers": _answers_with(10, questions)}, headers=asha)
    assert _level_two_unlocked(client, asha) is True
    assert _level_two_unlocked(client, bala) is False


def test_quiz_questions_never_include_the_answer_key(client):
    headers = signup(client)
    for path in ("/quiz/placement", "/quiz/level/1"):
        for question in client.get(path, headers=headers).json()["questions"]:
            assert set(question) == {"index", "question", "options"}
    lesson = client.get("/lessons/emergency-fund", headers=headers).json()
    for question in lesson["quiz"]:
        assert set(question) == {"index", "question", "options"}


def test_wrong_number_of_answers_is_a_400(client):
    headers = signup(client)
    assert client.post("/quiz/level/1", json={"answers": [0, 1]}, headers=headers).status_code == 400
    assert client.post("/quiz/level/1", json={"answers": [9] * 10}, headers=headers).status_code == 400


# --- Lesson quiz -------------------------------------------------------------

def test_passing_a_lesson_quiz_completes_the_lesson(client):
    headers = signup(client)
    questions = get_content().lessons["emergency-fund"].quiz

    failed = client.post(
        "/quiz/lesson/emergency-fund", json={"answers": _answers_with(1, questions)}, headers=headers
    ).json()
    assert failed["passed"] is False
    assert failed["lesson_completed"] is False

    passed = client.post(
        "/quiz/lesson/emergency-fund", json={"answers": _answers_with(len(questions), questions)}, headers=headers
    ).json()
    assert passed["score_pct"] == 100.0
    assert passed["lesson_completed"] is True
    assert all(result["explanation"] for result in passed["results"])

    assert client.get("/lessons/emergency-fund", headers=headers).json()["completed"] is True


# --- Placement quiz ----------------------------------------------------------

def test_placement_with_everything_wrong_recommends_the_first_lesson(client):
    headers = signup(client)
    questions = get_content().placement_quiz.questions
    result = client.post("/quiz/placement", json={"answers": [None] * len(questions)}, headers=headers).json()
    assert result["score_pct"] == 0.0
    assert result["recommended_slug"] == "income-and-expenses"
    assert not any(topic["known"] for topic in result["topics"])
    assert client.get("/auth/me", headers=headers).json()["placement_done"] is True


def test_placement_recommends_the_first_topic_the_student_does_not_know(client):
    headers = signup(client)
    questions = get_content().placement_quiz.questions
    # Right on the income and budgeting questions, "not sure" on everything else.
    answers = [
        q.correct if q.topic in ("income-and-expenses", "budgeting-50-30-20") else None
        for q in questions
    ]
    result = client.post("/quiz/placement", json={"answers": answers}, headers=headers).json()
    known = [topic["slug"] for topic in result["topics"] if topic["known"]]
    assert known == ["income-and-expenses", "budgeting-50-30-20"]
    assert result["recommended_slug"] == "emergency-fund"


def test_student_can_skip_only_the_topics_the_placement_quiz_marked_as_known(client):
    headers = signup(client)
    questions = get_content().placement_quiz.questions
    answers = [q.correct if q.topic == "income-and-expenses" else None for q in questions]
    client.post("/quiz/placement", json={"answers": answers}, headers=headers)

    not_known = client.post("/quiz/placement/skip", json={"slugs": ["scams-and-fraud"]}, headers=headers)
    assert not_known.status_code == 400

    skipped = client.post("/quiz/placement/skip", json={"slugs": ["income-and-expenses"]}, headers=headers)
    assert skipped.status_code == 200

    dashboard = client.get("/dashboard", headers=headers).json()
    assert dashboard["lessons_completed"] == 1
    assert dashboard["next_step"]["path"] == "/lessons/budgeting-50-30-20"


def test_placement_with_everything_right_knows_every_topic(client):
    headers = signup(client)
    questions = get_content().placement_quiz.questions
    result = client.post("/quiz/placement", json={"answers": [q.correct for q in questions]}, headers=headers).json()
    assert result["score_pct"] == 100.0
    assert all(topic["known"] for topic in result["topics"])
    assert result["recommended_slug"] is None
