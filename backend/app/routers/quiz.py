"""Quiz engine routes: placement quiz, end-of-lesson quizzes, and level quizzes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import QuizAttempt, User
from app.routers.lessons import lesson_summary, public_questions, require_unlocked
from app.schemas import (
    AttemptOut,
    LessonQuizResult,
    LevelQuizResult,
    PlacementResult,
    PlacementTopic,
    QuestionResultOut,
    QuizOut,
    QuizSubmission,
    SkipRequest,
)
from app.services import quiz_engine
from app.services.lessons.content import ContentStore, Question, get_content
from app.services.progress import completed_lesson_slugs, mark_lesson_complete, unlock_level
from app.services.streaks import record_activity

router = APIRouter(prefix="/quiz", tags=["quiz"])


def _grade_or_400(questions: list[Question], answers: list[int | None]) -> quiz_engine.Grade:
    """Grade a submission, turning malformed input into a 400 instead of a crash."""
    if len(answers) != len(questions):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"This quiz has {len(questions)} questions, got {len(answers)} answers"
        )
    if any(answer is not None and not 0 <= answer <= 3 for answer in answers):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Each answer must be an option number from 0 to 3, or null")
    return quiz_engine.grade(questions, answers)


def _save_attempt(
    db: Session, user: User, quiz_type: str, ref_id: str, grade: quiz_engine.Grade, extra: dict | None = None
) -> None:
    """Store the attempt (score and the answers given) and count it as activity."""
    db.add(
        QuizAttempt(
            user_id=user.id,
            quiz_type=quiz_type,
            ref_id=ref_id,
            score_pct=grade.score_pct,
            answers={"answers": [result.your_answer for result in grade.results], **(extra or {})},
        )
    )
    db.commit()
    record_activity(db, user.id)


def _results_out(grade: quiz_engine.Grade) -> list[QuestionResultOut]:
    return [
        QuestionResultOut(
            index=r.index,
            your_answer=r.your_answer,
            correct_answer=r.correct_answer,
            is_correct=r.is_correct,
            explanation=r.explanation,
        )
        for r in grade.results
    ]


# --- Placement quiz ---------------------------------------------------------

@router.get("/placement", response_model=QuizOut)
def get_placement_quiz(
    user: User = Depends(get_current_user), content: ContentStore = Depends(get_content)
) -> QuizOut:
    quiz = content.placement_quiz
    return QuizOut(title=quiz.title, description=quiz.description, questions=public_questions(quiz.questions))


@router.post("/placement", response_model=PlacementResult)
def submit_placement_quiz(
    body: QuizSubmission,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
) -> PlacementResult:
    grade = _grade_or_400(content.placement_quiz.questions, body.answers)

    lesson_order = [lesson.slug for lesson in content.lessons_for_level(1)]
    topics = quiz_engine.placement_topics(grade, lesson_order)
    recommended = quiz_engine.recommended_start(topics, lesson_order)

    known = [topic.topic for topic in topics if topic.known]
    _save_attempt(db, user, "placement", "placement", grade, extra={"known_topics": known})

    return PlacementResult(
        score_pct=grade.score_pct,
        correct_count=grade.correct_count,
        total=grade.total,
        topics=[
            PlacementTopic(
                slug=t.topic, title=content.lessons[t.topic].title, correct=t.correct, total=t.total, known=t.known
            )
            for t in topics
        ],
        recommended_slug=recommended,
        recommended_title=content.lessons[recommended].title if recommended else None,
        results=_results_out(grade),
    )


@router.post("/placement/skip", response_model=list[str])
def skip_known_topics(
    body: SkipRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[str]:
    """Mark lessons as completed because the placement quiz showed the student knows them.

    Only topics that the student's LATEST placement attempt marked as known can
    be skipped, so this cannot be used to tick off arbitrary lessons.
    """
    latest = db.scalar(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == user.id, QuizAttempt.quiz_type == "placement")
        .order_by(QuizAttempt.created_at.desc(), QuizAttempt.id.desc())
        .limit(1)
    )
    known = set(latest.answers.get("known_topics", [])) if latest else set()
    not_allowed = [slug for slug in body.slugs if slug not in known]
    if not_allowed:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"These topics were not marked as known by your placement quiz: {', '.join(not_allowed)}",
        )
    for slug in body.slugs:
        mark_lesson_complete(db, user.id, slug)
    return body.slugs


# --- End-of-lesson quiz -----------------------------------------------------

@router.post("/lesson/{slug}", response_model=LessonQuizResult)
def submit_lesson_quiz(
    slug: str,
    body: QuizSubmission,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
) -> LessonQuizResult:
    lesson = content.lessons.get(slug)
    if lesson is None or lesson.status != "published":
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Lesson not found")
    require_unlocked(db, user, lesson.level)

    grade = _grade_or_400(lesson.quiz, body.answers)
    _save_attempt(db, user, "lesson", slug, grade)

    # Passing the end quiz is what completes a lesson.
    passed = quiz_engine.passes_lesson_quiz(grade.score_pct)
    if passed:
        mark_lesson_complete(db, user.id, slug)

    return LessonQuizResult(
        score_pct=grade.score_pct,
        correct_count=grade.correct_count,
        total=grade.total,
        passed=passed,
        pass_pct=quiz_engine.LESSON_PASS_PCT,
        lesson_completed=slug in completed_lesson_slugs(db, user.id),
        results=_results_out(grade),
    )


# --- Level quiz and unlock --------------------------------------------------

@router.get("/level/{level}", response_model=QuizOut)
def get_level_quiz(
    level: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
) -> QuizOut:
    quiz = content.level_quizzes.get(level)
    if quiz is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This level has no quiz yet")
    require_unlocked(db, user, level)
    return QuizOut(
        title=quiz.title,
        description=quiz.description,
        questions=public_questions(quiz.questions),
        pass_pct=quiz_engine.LEVEL_PASS_PCT,
    )


@router.post("/level/{level}", response_model=LevelQuizResult)
def submit_level_quiz(
    level: int,
    body: QuizSubmission,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
) -> LevelQuizResult:
    quiz = content.level_quizzes.get(level)
    if quiz is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This level has no quiz yet")

    require_unlocked(db, user, level)

    grade = _grade_or_400(quiz.questions, body.answers)
    _save_attempt(db, user, "level", f"level-{level}", grade)

    # THE UNLOCK RULE: 70% or higher on the Level N quiz unlocks Level N+1.
    # Every attempt is stored, pass or fail, and a student can retry freely.
    # Once a level is unlocked it stays unlocked, even after a later low score.
    passed = quiz_engine.passes_level_quiz(grade.score_pct)
    next_level_exists = any(entry["level"] == level + 1 for entry in content.levels)
    newly_unlocked = unlock_level(db, user.id, level + 1) if passed and next_level_exists else False

    # Point the student at the lessons behind the questions they got wrong.
    wrong_topics = {result.topic for result in grade.results if not result.is_correct}
    completed = completed_lesson_slugs(db, user.id)
    revise = [
        lesson_summary(lesson, completed)
        for lesson in content.lessons_for_level(level)
        if lesson.slug in wrong_topics
    ]

    # THE ANSWER KEY RULE: because retries are unlimited, a failed attempt must
    # not show the correct answers. Otherwise anyone could fail once, copy the
    # key, and pass. A failed attempt shows only which questions were wrong and
    # which lessons to revise. The key and explanations appear after a pass.
    results = _results_out(grade)
    if not passed:
        results = [
            result.model_copy(update={"correct_answer": None, "explanation": ""}) for result in results
        ]

    return LevelQuizResult(
        score_pct=grade.score_pct,
        correct_count=grade.correct_count,
        total=grade.total,
        passed=passed,
        pass_pct=quiz_engine.LEVEL_PASS_PCT,
        unlocked_level=level + 1 if passed and next_level_exists else None,
        newly_unlocked=newly_unlocked,
        course_completed=passed and not next_level_exists,
        answers_shown=passed,
        revise=revise,
        results=results,
    )


@router.get("/attempts", response_model=list[AttemptOut])
def list_my_attempts(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[QuizAttempt]:
    """The logged-in student's quiz history, newest first."""
    return list(
        db.scalars(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == user.id)
            .order_by(QuizAttempt.created_at.desc(), QuizAttempt.id.desc())
            .limit(50)
        )
    )
