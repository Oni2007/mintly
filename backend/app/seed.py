"""Demo data. Run with:  docker compose exec backend python -m app.seed

Creates (or resets) three accounts:

    demo@mintly.local     / Demo@1234      a Level 1 student with progress, a 5-day
                                           streak and ~15 sample expenses this month
    advanced@mintly.local / Advanced@1234  a student with all three levels unlocked,
                                           for showing Level 2 and 3 lessons
    admin@mintly.local    / Admin@1234     an admin who can open /admin/tutor-log

Safe to run again: these accounts are deleted and rebuilt from scratch each time.
Other accounts are never touched.
"""

import os
from datetime import date, timedelta

from sqlalchemy import delete, select

from app.config import get_settings
from app.database import SessionLocal
from app.models import (
    ActivityDay,
    Expense,
    Lesson,
    LessonProgress,
    LevelUnlock,
    QuizAttempt,
    TutorLog,
    User,
)
from app.security import hash_password
from app.services.lessons.content import ContentStore, get_content
from app.services.lessons.sync import sync_lessons
from app.services.tutor import guardrail
from app.services.tutor.embeddings import get_embedder
from app.services.tutor.retrieval import search_chunks
from app.timeutil import today_local

DEMO_EMAIL, DEMO_PASSWORD = "demo@mintly.local", "Demo@1234"
ADVANCED_EMAIL, ADVANCED_PASSWORD = "advanced@mintly.local", "Advanced@1234"
ADMIN_EMAIL = "admin@mintly.local"
# Locally the documented password. On a public site set SEED_ADMIN_PASSWORD to something private.
DOCUMENTED_ADMIN_PASSWORD = "Admin@1234"
ADMIN_PASSWORD = os.environ.get("SEED_ADMIN_PASSWORD", DOCUMENTED_ADMIN_PASSWORD)

STREAK_DAYS = 5

# (days ago, category, rupees, note). Dates are clamped to the current month.
SAMPLE_EXPENSES = [
    (0, "Food", 120, "Canteen lunch"),
    (0, "Travel", 40, "Bus to college"),
    (1, "Food", 260, "Dinner with friends"),
    (1, "Study", 150, "Printouts and binding"),
    (2, "Phone/Internet", 299, "Monthly recharge"),
    (2, "Fun", 250, "Movie ticket"),
    (3, "Food", 90, "Chai and snacks"),
    (4, "Travel", 180, "Auto to railway station"),
    (5, "Study", 450, "Second-hand textbook"),
    (6, "Fun", 199, "Music subscription"),
    (7, "Food", 340, "Groceries"),
    (8, "Other", 200, "Birthday gift"),
    (9, "Travel", 60, "Metro card top-up"),
    (10, "Rent", 3500, "Hostel mess fee"),
    (11, "Food", 150, "Weekend breakfast"),
]

# A few expenses in the previous month, so the "compared with last month"
# insight on the dashboard has something to compare with.
LAST_MONTH_EXPENSES = [
    ("Rent", 3500, "Hostel mess fee"),
    ("Food", 1850, "Canteen and groceries"),
    ("Travel", 620, "Bus and auto"),
    ("Phone/Internet", 299, "Monthly recharge"),
    ("Fun", 780, "Movies and outings"),
]

# Questions for the sample tutor log, so the admin page has something to show
# before any live questions are asked. Nothing about them is made up: each one
# goes through the real guardrail and the real vector search below, and the
# log stores the similarity that was actually measured.
SAMPLE_TUTOR_QUESTIONS = [
    "What is an emergency fund?",
    "How does the 50/30/20 rule work?",
    "What is a credit score?",               # Level 2: locked for the demo student
    "How do I get a driving licence?",
    "How do I start a small business?",
    "Which stock should I buy this week?",
]


def _reset_user(db, *, name: str, email: str, password: str, is_admin: bool = False) -> User:
    """Delete the account if it exists (its data goes with it) and create it fresh."""
    db.execute(delete(User).where(User.email == email))
    user = User(name=name, email=email, password_hash=hash_password(password), is_admin=is_admin)
    db.add(user)
    db.flush()
    db.add(LevelUnlock(user_id=user.id, level=1))
    return user


def _answer_key(content: ContentStore, quiz_type: str, ref: str) -> list[int]:
    """The correct answers for a quiz, used to seed attempts with honest scores."""
    if quiz_type == "lesson":
        return [question.correct for question in content.lessons[ref].quiz]
    return [question.correct for question in content.level_quizzes[int(ref)].questions]


def _seed_tutor_log(db, user: User, unlocked: set[int]) -> None:
    """Log the sample questions with the outcome the real pipeline would give
    (without calling an LLM): refused, not_covered, locked or answered."""
    threshold = get_settings().tutor_min_similarity
    embedder = get_embedder()
    for question in SAMPLE_TUTOR_QUESTIONS:
        if guardrail.is_investment_advice_request(question):
            db.add(TutorLog(user_id=user.id, question=question, outcome="refused"))
            continue
        best = search_chunks(db, embedder.embed_query(question), top_k=1)[0]
        if best.similarity < threshold:
            outcome, lesson_id = "not_covered", None
        elif best.lesson.level not in unlocked:
            outcome, lesson_id = "locked", best.lesson.id
        else:
            outcome, lesson_id = "answered", best.lesson.id
        db.add(
            TutorLog(
                user_id=user.id,
                question=question,
                outcome=outcome,
                top_similarity=round(best.similarity, 4),
                lesson_id=lesson_id,
            )
        )


def _seed_demo_student(db, user: User, content: ContentStore, today: date) -> None:
    lesson_ids = {slug: lesson_id for slug, lesson_id in db.execute(select(Lesson.slug, Lesson.id))}

    # Placement quiz: 5 of 8 correct. Both income questions and the emergency
    # fund question were right, so those two topics count as known.
    db.add(
        QuizAttempt(
            user_id=user.id,
            quiz_type="placement",
            ref_id="placement",
            score_pct=62.5,
            answers={"answers": [1, 3, 0, 1, 1, 0, 1, None], "known_topics": ["income-and-expenses", "emergency-fund"]},
        )
    )

    # Two lessons completed, each through its end-of-lesson quiz.
    for slug, score, answers in [
        ("income-and-expenses", 100.0, [1, 2, 1, 3]),
        ("budgeting-50-30-20", 75.0, [2, 3, 1, 1]),
    ]:
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson_ids[slug]))
        db.add(QuizAttempt(user_id=user.id, quiz_type="lesson", ref_id=slug, score_pct=score, answers={"answers": answers}))

    # A 5-day streak: active today and on each of the 4 days before.
    for days_ago in range(STREAK_DAYS):
        db.add(ActivityDay(user_id=user.id, day=today - timedelta(days=days_ago)))

    # About 15 expenses, all inside the current month so the dashboard chart is full.
    first_of_month = today.replace(day=1)
    for days_ago, category, rupees, note in SAMPLE_EXPENSES:
        db.add(
            Expense(
                user_id=user.id,
                amount_paise=rupees * 100,
                category=category,
                spent_on=max(today - timedelta(days=days_ago), first_of_month),
                note=note,
                is_sample=True,
            )
        )
    last_month_day = first_of_month - timedelta(days=10)
    for category, rupees, note in LAST_MONTH_EXPENSES:
        db.add(
            Expense(
                user_id=user.id, amount_paise=rupees * 100, category=category,
                spent_on=last_month_day, note=note, is_sample=True,
            )
        )

    _seed_tutor_log(db, user, unlocked={1})


def _seed_advanced_student(db, user: User, content: ContentStore, today: date) -> None:
    """All three levels unlocked: Level 1 finished, Level 2 finished, Level 3 started."""
    lesson_ids = {slug: lesson_id for slug, lesson_id in db.execute(select(Lesson.slug, Lesson.id))}

    for level in (2, 3):
        db.add(LevelUnlock(user_id=user.id, level=level))

    # Every Level 1 and Level 2 lesson, and the first Level 3 lesson, completed
    # with a full-marks lesson quiz.
    finished = content.lessons_for_level(1) + content.lessons_for_level(2) + content.lessons_for_level(3)[:1]
    for lesson in finished:
        db.add(LessonProgress(user_id=user.id, lesson_id=lesson_ids[lesson.slug]))
        db.add(
            QuizAttempt(
                user_id=user.id, quiz_type="lesson", ref_id=lesson.slug, score_pct=100.0,
                answers={"answers": _answer_key(content, "lesson", lesson.slug)},
            )
        )

    # The two level quizzes that unlocked Levels 2 and 3: 8 of 10 and 9 of 10.
    for level, correct_count in ((1, 8), (2, 9)):
        key = _answer_key(content, "level", str(level))
        answers = [a if index < correct_count else (a + 1) % 4 for index, a in enumerate(key)]
        db.add(
            QuizAttempt(
                user_id=user.id, quiz_type="level", ref_id=f"level-{level}",
                score_pct=round(100 * correct_count / len(key), 2), answers={"answers": answers},
            )
        )

    for days_ago in range(12):
        db.add(ActivityDay(user_id=user.id, day=today - timedelta(days=days_ago)))


def _is_local_database() -> bool:
    from urllib.parse import urlparse
    return urlparse(get_settings().database_url.replace("+psycopg", "", 1)).hostname in {None, "db", "localhost", "127.0.0.1", "::1"}


def seed() -> None:
    if not _is_local_database() and ADMIN_PASSWORD == DOCUMENTED_ADMIN_PASSWORD:
        raise SystemExit("Refusing to seed a non-local database with the documented admin password. Set SEED_ADMIN_PASSWORD first.")
    today = today_local()
    content = get_content()
    with SessionLocal() as db:
        # Make sure the lessons exist (a no-op if the backend already loaded them).
        sync_lessons(db, content, get_embedder())

        demo = _reset_user(db, name="Demo Student", email=DEMO_EMAIL, password=DEMO_PASSWORD)
        advanced = _reset_user(db, name="Advanced Student", email=ADVANCED_EMAIL, password=ADVANCED_PASSWORD)
        _reset_user(db, name="Mintly Admin", email=ADMIN_EMAIL, password=ADMIN_PASSWORD, is_admin=True)
        _seed_demo_student(db, demo, content, today)
        _seed_advanced_student(db, advanced, content, today)
        db.commit()

    print("Seeded demo data:")
    print(f"  student   {DEMO_EMAIL} / {DEMO_PASSWORD}   (Level 1)")
    print(f"  student   {ADVANCED_EMAIL} / {ADVANCED_PASSWORD}   (all levels unlocked)")
    shown = ADMIN_PASSWORD if ADMIN_PASSWORD == DOCUMENTED_ADMIN_PASSWORD else "(your SEED_ADMIN_PASSWORD)"
    print(f"  admin     {ADMIN_EMAIL} / {shown}")


if __name__ == "__main__":
    seed()
