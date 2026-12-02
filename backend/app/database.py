"""SQLAlchemy engine, session factory and the FastAPI `get_db` dependency."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

# prepare_threshold=None turns off server-side prepared statements, which connection
# poolers (Neon's, on Vercel) do not support. It costs nothing on a plain connection.
engine = create_engine(
    get_settings().database_url, pool_pre_ping=True, connect_args={"prepare_threshold": None}
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Base class for every ORM model in app/models.py."""


def get_db() -> Iterator[Session]:
    """One database session per request, always closed afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
