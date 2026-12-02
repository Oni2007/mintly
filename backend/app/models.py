"""Database tables.

Every table that holds student data has a `user_id`, and every query in the
routers filters on the logged-in user's id. That is how one student is kept from
seeing another student's data.

Schema changes go through Alembic (backend/alembic/versions), never create_all().
"""

from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

EMBEDDING_DIMENSIONS = 384  # output size of BAAI/bge-small-en-v1.5


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Lesson(Base):
    """Lesson metadata. The lesson text itself lives in backend/content/levelN/*.md."""

    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    level: Mapped[int] = mapped_column(Integer)
    order: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200))
    # Hash of the Markdown file. Lessons are re-chunked and re-embedded only
    # when this changes (see services/lessons/sync.py).
    content_hash: Mapped[str] = mapped_column(String(64))
    sources: Mapped[list] = mapped_column(JSONB, default=list)
    status: Mapped[str] = mapped_column(String(20), default="draft")  # draft | published

    chunks: Mapped[list["LessonChunk"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan"
    )


class LessonChunk(Base):
    """One searchable piece of a lesson, with its embedding (the vector store)."""

    __tablename__ = "lesson_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), index=True)
    section_anchor: Mapped[str] = mapped_column(String(120))  # e.g. "where-to-keep-it"
    section_title: Mapped[str] = mapped_column(String(200))   # e.g. "Where to keep it"
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIMENSIONS))

    lesson: Mapped[Lesson] = relationship(back_populates="chunks")


class LessonProgress(Base):
    __tablename__ = "lesson_progress"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    quiz_type: Mapped[str] = mapped_column(String(20))  # placement | lesson | level
    # Which quiz: "placement", a lesson slug, or "level-1".
    ref_id: Mapped[str] = mapped_column(String(100))
    score_pct: Mapped[float] = mapped_column(Float)
    answers: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LevelUnlock(Base):
    __tablename__ = "level_unlocks"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    level: Mapped[int] = mapped_column(Integer, primary_key=True)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (
        # Also enforced by the API. See alembic/versions/0002_expense_rules.py.
        CheckConstraint("amount_paise > 0", name="ck_expenses_amount_positive"),
        Index("ix_expenses_user_month", "user_id", "spent_on"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    # Money is stored as whole paise (₹1 = 100 paise) so there is no float rounding.
    amount_paise: Mapped[int] = mapped_column(Integer)
    category: Mapped[str] = mapped_column(String(40))
    spent_on: Mapped[date] = mapped_column(Date, index=True)
    note: Mapped[str] = mapped_column(String(200), default="", server_default="")
    # True only for rows created by app/seed.py. The UI labels these
    # "Sample data (illustrative)".
    is_sample: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")


class ActivityDay(Base):
    """One row per (student, calendar day) on which they did anything. Used for streaks."""

    __tablename__ = "activity_days"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)


class TutorLog(Base):
    """Every question asked to the tutor, and what happened to it."""

    __tablename__ = "tutor_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question: Mapped[str] = mapped_column(Text)
    top_similarity: Mapped[float | None] = mapped_column(Float, nullable=True)
    outcome: Mapped[str] = mapped_column(String(20), index=True)  # answered | not_covered | refused | offline
    lesson_id: Mapped[int | None] = mapped_column(
        ForeignKey("lessons.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
