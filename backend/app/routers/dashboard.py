"""Dashboard: one call that gathers everything the home screen shows.

All of it is read from PostgreSQL for the logged-in student only.
"""

from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import ActivityDay, QuizAttempt, User
from app.schemas import DashboardOut, LastQuiz, LevelProgress, NextStep, WeekDay
from app.services.budget import monthly_summary, spending_insights
from app.services.lessons.content import ContentStore, get_content
from app.services.progress import (
    best_level_quiz_score,
    completed_lesson_slugs,
    next_lesson,
    unlocked_levels,
)
from app.services.quiz_engine import passes_level_quiz
from app.services.streaks import compute_streak
from app.timeutil import today_local

router = APIRouter(tags=["dashboard"])


def _quiz_label(attempt: QuizAttempt, content: ContentStore) -> str:
    if attempt.quiz_type == "placement":
        return "Placement quiz"
    if attempt.quiz_type == "level":
        return f"Level {attempt.ref_id.removeprefix('level-')} quiz"
    lesson = content.lessons.get(attempt.ref_id)
    return f"Lesson quiz: {lesson.title if lesson else attempt.ref_id}"


def _next_step(content: ContentStore, levels: list[LevelProgress], completed: set[str]) -> NextStep:
    """What the student should do next.

    Walk the levels in order. In the first unlocked level whose quiz is not yet
    passed: the next unread lesson, or, when every lesson is read, the quiz.
    A level whose quiz is passed is skipped, even if some lessons are unread:
    the student has shown they know it.
    """
    for progress in levels:
        if not progress.unlocked:
            break
        if progress.quiz_passed:
            continue
        lesson = next_lesson(content, completed, level=progress.level)
        if lesson is not None:
            return NextStep(
                kind="lesson",
                title=lesson.title,
                path=f"/lessons/{lesson.slug}",
                reason=f"Level {progress.level}, lesson {lesson.order} of {progress.total}",
            )
        return NextStep(
            kind="level_quiz",
            title=f"Level {progress.level} quiz",
            path=f"/quiz/level/{progress.level}",
            reason="You have finished every lesson in this level. Score 70% or more to move on.",
        )
    return NextStep(
        kind="done",
        title="You have finished the course",
        path="/learn",
        reason="All three levels are complete. Revise any lesson or ask the tutor.",
    )


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
) -> DashboardOut:
    today = today_local()
    unlocked = unlocked_levels(db, user.id)
    level = max(unlocked)
    completed = completed_lesson_slugs(db, user.id)

    # Progress in every level that has lessons.
    levels = []
    for entry in content.levels:
        lessons = content.lessons_for_level(entry["level"])
        if not lessons:
            continue
        best = best_level_quiz_score(db, user.id, entry["level"])
        levels.append(
            LevelProgress(
                level=entry["level"],
                title=entry["title"],
                unlocked=entry["level"] in unlocked,
                completed=sum(lesson.slug in completed for lesson in lessons),
                total=len(lessons),
                quiz_passed=best is not None and passes_level_quiz(best),
            )
        )
    current = next((p for p in levels if p.level == level), levels[0])

    # Streak and the last seven days.
    active_days = set(db.scalars(select(ActivityDay.day).where(ActivityDay.user_id == user.id)))
    week = [
        WeekDay(day=today - timedelta(days=offset), active=today - timedelta(days=offset) in active_days)
        for offset in range(6, -1, -1)
    ]

    attempts = list(
        db.scalars(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id)
            .order_by(QuizAttempt.created_at.desc(), QuizAttempt.id.desc())
            .limit(5)
        )
    )
    recent = [
        LastQuiz(label=_quiz_label(a, content), score_pct=a.score_pct, created_at=a.created_at) for a in attempts
    ]

    return DashboardOut(
        name=user.name,
        current_level=level,
        level_title=content.level_title(level),
        last_quiz=recent[0] if recent else None,
        recent_quizzes=recent,
        streak_days=compute_streak(active_days, today),
        active_today=today in active_days,
        week=week,
        lessons_completed=current.completed,
        lessons_total=current.total,
        levels=levels,
        next_step=_next_step(content, levels, completed),
        spending=monthly_summary(db, user.id, today),
        insights=spending_insights(db, user.id, today),
    )
