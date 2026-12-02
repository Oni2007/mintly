"""Lesson completion and level unlocks, shared by several routers.

Levels are locked on the SERVER, not just hidden in the browser: every route
that serves a lesson, a quiz or a tutor answer checks `unlocked_levels()` first.
"""

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.models import Lesson, LessonProgress, LevelUnlock, QuizAttempt
from app.services.lessons.content import ContentStore, LessonContent


def completed_lesson_slugs(db: Session, user_id: int) -> set[str]:
    rows = db.scalars(
        select(Lesson.slug)
        .join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
        .where(LessonProgress.user_id == user_id)
    )
    return set(rows)


def mark_lesson_complete(db: Session, user_id: int, slug: str) -> bool:
    """Mark a lesson as completed. Returns False if the lesson does not exist."""
    lesson_id = db.scalar(select(Lesson.id).where(Lesson.slug == slug))
    if lesson_id is None:
        return False
    db.execute(
        insert(LessonProgress).values(user_id=user_id, lesson_id=lesson_id).on_conflict_do_nothing()
    )
    db.commit()
    return True


def unlocked_levels(db: Session, user_id: int) -> set[int]:
    """The levels this student may open. Level 1 is open to everyone."""
    return set(db.scalars(select(LevelUnlock.level).where(LevelUnlock.user_id == user_id))) | {1}


def current_level(db: Session, user_id: int) -> int:
    """The highest level this student has unlocked."""
    return max(unlocked_levels(db, user_id))


def unlock_level(db: Session, user_id: int, level: int) -> bool:
    """Unlock a level. Returns True if it was newly unlocked, False if it already was."""
    if db.get(LevelUnlock, (user_id, level)) is not None:
        return False
    db.add(LevelUnlock(user_id=user_id, level=level))
    db.commit()
    return True


def how_to_unlock(level: int) -> str:
    """The sentence shown wherever a student meets a locked level."""
    return f"Level {level} is locked. Score 70% or more on the Level {level - 1} quiz to unlock it."


def best_level_quiz_score(db: Session, user_id: int, level: int) -> float | None:
    return db.scalar(
        select(func.max(QuizAttempt.score_pct)).where(
            QuizAttempt.user_id == user_id,
            QuizAttempt.quiz_type == "level",
            QuizAttempt.ref_id == f"level-{level}",
        )
    )


def next_lesson(content: ContentStore, completed: set[str], level: int = 1) -> LessonContent | None:
    """The first lesson of the level, in order, that is not completed yet."""
    for lesson in content.lessons_for_level(level):
        if lesson.slug not in completed:
            return lesson
    return None
