"""AI tutor routes. The logic lives in services/tutor/pipeline.py."""

from dataclasses import asdict

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.ratelimit import check_rate_limit
from app.schemas import TutorAnswer, TutorQuestion
from app.services.lessons.content import ContentStore, get_content
from app.services.progress import unlocked_levels
from app.services.streaks import record_activity
from app.services.tutor.embeddings import Embedder, get_embedder
from app.services.tutor.llm import LLMProvider, get_llm_provider
from app.services.tutor.pipeline import ask_tutor

router = APIRouter(prefix="/tutor", tags=["tutor"])

QUESTIONS_PER_MINUTE = 20


@router.post("/ask", response_model=TutorAnswer)
def ask(
    body: TutorQuestion,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    content: ContentStore = Depends(get_content),
    embedder: Embedder = Depends(get_embedder),
    provider: LLMProvider | None = Depends(get_llm_provider),
) -> TutorAnswer:
    # One account cannot flood the LLM: each call may cost money or a minute of CPU.
    check_rate_limit(f"tutor:{user.id}", limit=QUESTIONS_PER_MINUTE, window_seconds=60)

    unlocked = unlocked_levels(db, user.id)
    reply = ask_tutor(
        db,
        user,
        body.question,
        level=max(unlocked),
        unlocked=unlocked,
        content=content,
        embedder=embedder,
        provider=provider,
    )
    record_activity(db, user.id)  # asking the tutor counts towards the streak
    return TutorAnswer(**asdict(reply))
