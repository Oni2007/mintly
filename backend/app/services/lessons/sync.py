"""Loads lessons from Markdown into PostgreSQL + pgvector. Runs at backend start.

Safe to run any number of times (idempotent): a lesson is re-chunked and
re-embedded only when the hash of its Markdown file has changed.
"""

import logging

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import Lesson, LessonChunk
from app.services.lessons.chunker import chunk_lesson, text_for_embedding
from app.services.lessons.content import ContentStore
from app.services.tutor.embeddings import Embedder

logger = logging.getLogger(__name__)


def sync_lessons(db: Session, content: ContentStore, embedder: Embedder) -> dict[str, int]:
    """Make the lessons and lesson_chunks tables match the content folder."""
    stats = {"unchanged": 0, "embedded": 0, "retired": 0}

    for lesson in content.lessons.values():
        row = db.scalar(select(Lesson).where(Lesson.slug == lesson.slug))

        if row is not None and row.content_hash == lesson.content_hash:
            stats["unchanged"] += 1
            continue

        if row is None:
            row = Lesson(slug=lesson.slug)
            db.add(row)

        # Metadata comes straight from the frontmatter.
        row.level = lesson.level
        row.order = lesson.order
        row.title = lesson.title
        row.sources = lesson.sources
        row.status = lesson.status
        row.content_hash = lesson.content_hash
        db.flush()  # gives a new row its id

        # Replace this lesson's chunks: delete the old ones, embed the new ones.
        db.execute(delete(LessonChunk).where(LessonChunk.lesson_id == row.id))
        chunks = chunk_lesson(lesson)
        vectors = embedder.embed_passages([text_for_embedding(lesson.title, c) for c in chunks])
        for chunk, vector in zip(chunks, vectors):
            db.add(
                LessonChunk(
                    lesson_id=row.id,
                    section_anchor=chunk.section_anchor,
                    section_title=chunk.section_title,
                    text=chunk.text,
                    embedding=vector,
                )
            )
        stats["embedded"] += 1
        logger.info("Embedded lesson %r: %d chunks", lesson.slug, len(chunks))

    # A lesson whose file was deleted is turned back into a draft (hidden from
    # students and from the tutor). The row stays, because progress and tutor
    # logs point at it.
    for row in db.scalars(select(Lesson).where(Lesson.slug.notin_(content.lessons.keys()))):
        if row.status != "draft":
            row.status = "draft"
            stats["retired"] += 1

    db.commit()
    return stats
