"""Vector search over lesson chunks (the "R" in RAG)."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Lesson, LessonChunk

TOP_K = 3


@dataclass
class Hit:
    chunk: LessonChunk
    lesson: Lesson
    similarity: float  # cosine similarity: 1.0 = same meaning, near 0 = unrelated


def search_chunks(db: Session, query_embedding: list[float], top_k: int = TOP_K) -> list[Hit]:
    """Return the `top_k` chunks closest in meaning to the question.

    pgvector's `<=>` operator is cosine DISTANCE (0 = identical), so
    similarity = 1 - distance. Draft lessons are never searched.
    """
    distance = LessonChunk.embedding.cosine_distance(query_embedding)
    rows = db.execute(
        select(LessonChunk, Lesson, (1 - distance).label("similarity"))
        .join(Lesson, Lesson.id == LessonChunk.lesson_id)
        .where(Lesson.status == "published")
        .order_by(distance)
        .limit(top_k)
    ).all()
    return [Hit(chunk=chunk, lesson=lesson, similarity=float(similarity)) for chunk, lesson, similarity in rows]
