"""Learning streak: consecutive days with any lesson, quiz or tutor activity."""

from datetime import date, timedelta

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import ActivityDay
from app.services.lessons.content import get_content
from app.services.streaks import compute_streak, record_activity
from app.timeutil import today_local
from tests.conftest import FakeLLM, signup, use_llm

TODAY = date(2026, 11, 13)


def _days_ago(*offsets: int) -> set[date]:
    return {TODAY - timedelta(days=offset) for offset in offsets}


# --- The calculation (pure function) ----------------------------------------

def test_no_activity_means_no_streak():
    assert compute_streak(set(), TODAY) == 0


def test_active_only_today_is_a_streak_of_one():
    assert compute_streak(_days_ago(0), TODAY) == 1


def test_five_days_in_a_row_ending_today():
    assert compute_streak(_days_ago(0, 1, 2, 3, 4), TODAY) == 5


def test_streak_is_still_alive_if_today_has_no_activity_yet():
    # Active yesterday and the two days before: the student has until midnight.
    assert compute_streak(_days_ago(1, 2, 3), TODAY) == 3


def test_missing_yesterday_and_today_breaks_the_streak():
    assert compute_streak(_days_ago(2, 3, 4), TODAY) == 0


def test_a_gap_stops_the_count():
    # Today and yesterday count. The gap at "2 days ago" hides the older days.
    assert compute_streak(_days_ago(0, 1, 3, 4, 5), TODAY) == 2


def test_streak_counts_across_a_month_boundary():
    first_of_month = date(2026, 12, 1)
    days = {date(2026, 12, 1), date(2026, 11, 30), date(2026, 11, 29)}
    assert compute_streak(days, first_of_month) == 3


# --- Recording activity through the API --------------------------------------

def _streak(client, headers) -> tuple[int, bool]:
    dashboard = client.get("/dashboard", headers=headers).json()
    return dashboard["streak_days"], dashboard["active_today"]


def test_a_new_student_has_no_streak(client):
    headers = signup(client)
    assert _streak(client, headers) == (0, False)


def test_opening_a_lesson_starts_the_streak(client):
    headers = signup(client)
    client.get("/lessons/income-and-expenses", headers=headers)
    assert _streak(client, headers) == (1, True)


def test_submitting_a_quiz_counts_as_activity(client):
    headers = signup(client)
    questions = get_content().placement_quiz.questions
    client.post("/quiz/placement", json={"answers": [None] * len(questions)}, headers=headers)
    assert _streak(client, headers) == (1, True)


def test_asking_the_tutor_counts_as_activity(client):
    use_llm(FakeLLM())
    headers = signup(client)
    client.post("/tutor/ask", json={"question": "What is an emergency fund?"}, headers=headers)
    assert _streak(client, headers) == (1, True)


def test_logging_an_expense_does_not_count_as_learning_activity(client):
    headers = signup(client)
    expense = {"amount_paise": 1000, "category": "Food", "spent_on": "2025-01-03", "note": ""}
    client.post("/expenses", json=expense, headers=headers)
    assert _streak(client, headers) == (0, False)


def test_many_actions_on_one_day_are_one_streak_day(client):
    headers = signup(client)
    for _ in range(3):
        client.get("/lessons/income-and-expenses", headers=headers)
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ActivityDay)) == 1
    assert _streak(client, headers) == (1, True)


def test_streak_grows_with_earlier_days_and_belongs_to_one_student(client):
    asha = signup(client, "asha@example.com")
    bala = signup(client, "bala@example.com")
    asha_id = client.get("/auth/me", headers=asha).json()["id"]

    today = today_local()
    with SessionLocal() as db:
        for offset in range(4):  # today and the three days before
            record_activity(db, asha_id, today - timedelta(days=offset))

    assert _streak(client, asha) == (4, True)
    assert _streak(client, bala) == (0, False)
