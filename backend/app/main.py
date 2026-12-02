"""Mintly backend: FastAPI application.

    Student -> React frontend -> JWT auth -> this API
                                              |- Lessons service   (routers/lessons.py)
                                              |- AI tutor (RAG)    (routers/tutor.py)
                                              |- Quiz engine       (routers/quiz.py)
                                              |- Budget tracker    (routers/budget.py)
                                              '- Dashboard         (routers/dashboard.py)

Interactive API docs: http://localhost:8000/docs
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import DEV_JWT_SECRET, get_settings
from app.database import SessionLocal
from app.routers import admin, auth, budget, dashboard, lessons, quiz, tutor
from app.services.lessons.content import get_content
from app.services.lessons.sync import sync_lessons
from app.services.tutor.embeddings import get_embedder

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("mintly")

BACKEND_DIR = Path(__file__).resolve().parent.parent


def run_migrations() -> None:
    """Bring the database schema up to date (same as `alembic upgrade head`)."""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")


def load_lessons() -> None:
    """Read lessons from Markdown and upsert their chunks into pgvector."""
    with SessionLocal() as db:
        stats = sync_lessons(db, get_content(), get_embedder())
    logger.info("Lessons synced: %s", stats)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once when the backend starts: migrate, then load lessons."""
    settings = get_settings()
    if settings.jwt_secret == DEV_JWT_SECRET:
        logger.warning("JWT_SECRET is the built-in development value. Set your own in .env.")
    if settings.run_startup_tasks:
        run_migrations()
        load_lessons()
    else:
        logger.info("RUN_STARTUP_TASKS=false: skipping migrations and lesson loading")
    logger.info(
        "Tutor ready. LLM provider: %s, model: %s, minimum similarity: %.3f",
        settings.provider,
        settings.llm_model if settings.provider != "none" else "-",
        settings.tutor_min_similarity,
    )
    yield


app = FastAPI(
    title="Mintly",
    description="Finance literacy for college students in India. Education only, not financial advice.",
    version="1.0.0",
    lifespan=lifespan,
)

# The React dev server runs on another port, so the browser needs CORS permission.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(lessons.router)
app.include_router(quiz.router)
app.include_router(tutor.router)
app.include_router(budget.router)
app.include_router(dashboard.router)
app.include_router(admin.router)

# EXTENSION POINT (planned, not built): notes PDF upload with summary, flashcards
# and quiz. Add routers/notes.py + services/notes/ and include the router here.
# The chunker, embedder and LLM providers can be reused as they are.


@app.get("/health", tags=["health"])
def health() -> dict:
    settings = get_settings()
    return {"status": "ok", "llm_provider": settings.provider}
