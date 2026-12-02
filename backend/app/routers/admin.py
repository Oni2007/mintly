"""Admin routes. Only users with is_admin = true can call these."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.deps import get_admin_user
from app.models import Lesson, TutorLog, User
from app.schemas import TutorLogOut, TutorLogPage

router = APIRouter(prefix="/admin", tags=["admin"])

OUTCOMES = ["answered", "not_covered", "locked", "refused", "offline"]


@router.get("/tutor-log", response_model=TutorLogPage)
def tutor_log(
    outcome: str = Query(default="not_covered", description="not_covered | locked | refused | answered | offline | all"),
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
) -> TutorLogPage:
    """Questions students asked the tutor, newest first.

    The default view is the unanswered ("not_covered") questions: each one is a
    topic a student wanted and the lessons do not teach yet.
    """
    counts = dict.fromkeys(OUTCOMES, 0)
    for name, count in db.execute(select(TutorLog.outcome, func.count()).group_by(TutorLog.outcome)):
        counts[name] = count

    query = (
        select(TutorLog, User.email, Lesson.title)
        .join(User, User.id == TutorLog.user_id)
        .outerjoin(Lesson, Lesson.id == TutorLog.lesson_id)
        .order_by(TutorLog.created_at.desc(), TutorLog.id.desc())
        .limit(200)
    )
    if outcome in OUTCOMES:
        query = query.where(TutorLog.outcome == outcome)

    logs = [
        TutorLogOut(
            id=log.id,
            question=log.question,
            outcome=log.outcome,
            top_similarity=log.top_similarity,
            lesson_title=lesson_title,
            user_email=email,
            created_at=log.created_at,
        )
        for log, email, lesson_title in db.execute(query)
    ]
    return TutorLogPage(counts=counts, min_similarity=get_settings().tutor_min_similarity, logs=logs)
