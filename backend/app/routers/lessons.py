"""Lessons service: the level map and the lesson pages."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import LessonDetail, LessonSummary, LevelOut, PublicQuestion, SectionOut
from app.services.lessons.content import ContentStore, LessonContent, Question, get_content
from app.services.progress import (
    best_level_quiz_score,
    completed_lesson_slugs,
    how_to_unlock,
    unlocked_levels,
)
from app.services.quiz_engine import LESSON_PASS_PCT, passes_level_quiz
from app.services.streaks import record_activity

router = APIRouter(tags=["lessons"])

WORDS_PER_MINUTE = 180  # a comfortable reading speed for study material


def public_questions(questions: list[Question]) -> list[PublicQuestion]:
    """Strip the answer key before questions leave the server."""
    return [
        PublicQuestion(index=index, question=q.question, options=q.options)
        for index, q in enumerate(questions)
    ]


def reading_minutes(lesson: LessonContent) -> int:
    words = sum(len(section.markdown.split()) for section in lesson.sections)
    return max(1, round(words / WORDS_PER_MINUTE))


def lesson_summary(lesson: LessonContent, completed: set[str]) -> LessonSummary:
    return LessonSummary(
        slug=lesson.slug,
        title=lesson.title,
        order=lesson.order,
        summary=lesson.summary,
        completed=lesson.slug in completed,
        minutes=reading_minutes(lesson),
    )


def require_unlocked(db: Session, user: User, level: int) -> None:
    """403 unless the student has unlocked this level. Called by every route
    that serves level content, so hiding a link in the browser is never the
    only thing protecting a locked lesson."""
    if level not in unlocked_levels(db, user.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, how_to_unlock(level))


@router.get("/levels", response_model=list[LevelOut])
def list_levels(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
) -> list[LevelOut]:
    """The level map. Locked levels still list their lesson titles, so students
    can see what is ahead, but the lessons themselves cannot be opened."""
    completed = completed_lesson_slugs(db, user.id)
    unlocked = unlocked_levels(db, user.id)

    levels = []
    for entry in content.levels:
        number = entry["level"]
        best_score = best_level_quiz_score(db, user.id, number)
        levels.append(
            LevelOut(
                level=number,
                title=entry["title"],
                description=entry.get("description", ""),
                built=bool(entry.get("built")),
                unlocked=number in unlocked,
                planned_topics=entry.get("planned_topics", []),
                lessons=[lesson_summary(lesson, completed) for lesson in content.lessons_for_level(number)],
                quiz_available=number in content.level_quizzes,
                quiz_best_score=best_score,
                quiz_passed=best_score is not None and passes_level_quiz(best_score),
            )
        )
    return levels


@router.get("/lessons/{slug}", response_model=LessonDetail)
def get_lesson(
    slug: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
) -> LessonDetail:
    lesson = content.lessons.get(slug)
    if lesson is None or lesson.status != "published":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lesson not found")
    require_unlocked(db, user, lesson.level)

    # Opening a lesson counts as learning activity for today's streak.
    record_activity(db, user.id)

    siblings = content.lessons_for_level(lesson.level)
    position = [s.slug for s in siblings].index(slug)

    return LessonDetail(
        slug=lesson.slug,
        title=lesson.title,
        level=lesson.level,
        level_title=content.level_title(lesson.level),
        order=lesson.order,
        summary=lesson.summary,
        minutes=reading_minutes(lesson),
        completed=slug in completed_lesson_slugs(db, user.id),
        key_terms=lesson.key_terms,
        sections=[SectionOut(anchor=s.anchor, title=s.title, markdown=s.markdown) for s in lesson.sections],
        sources=lesson.sources,
        quiz=public_questions(lesson.quiz),
        quiz_pass_pct=LESSON_PASS_PCT,
        previous_slug=siblings[position - 1].slug if position > 0 else None,
        next_slug=siblings[position + 1].slug if position + 1 < len(siblings) else None,
    )
