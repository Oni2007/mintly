"""Shared test setup.

Tests run against a SEPARATE database, `mintly_test`, on the same PostgreSQL
server (they need real pgvector). The demo database is never touched.

The embedding model is real (it is baked into the image). The LLM is always
faked: tests never call Anthropic or Ollama.
"""

import os

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

# --- Point the app at the test database BEFORE any app module is imported. ---
_main_url = make_url(os.environ.get("DATABASE_URL", "postgresql+psycopg://mintly:mintly@db:5432/mintly"))
TEST_DATABASE = "mintly_test"
os.environ["DATABASE_URL"] = _main_url.set(database=TEST_DATABASE).render_as_string(hide_password=False)
os.environ["LLM_PROVIDER"] = "none"
os.environ["JWT_SECRET"] = "test-secret-not-used-anywhere-else-0123456789"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.main import app, load_lessons, run_migrations  # noqa: E402
from app.models import User  # noqa: E402
from app.ratelimit import clear_rate_limits  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services.tutor.llm import LLMUnavailable, get_llm_provider  # noqa: E402

# Tables that hold student data. Lessons and chunks are kept between tests.
USER_TABLES = "tutor_logs, activity_days, expenses, level_unlocks, quiz_attempts, lesson_progress, users"


@pytest.fixture(scope="session", autouse=True)
def prepared_database():
    """Once per test run: create mintly_test, migrate it, load and embed the lessons."""
    admin_engine = create_engine(_main_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        exists = connection.scalar(text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DATABASE})
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE}"'))
    admin_engine.dispose()

    run_migrations()
    load_lessons()


@pytest.fixture
def client():
    """An API client with empty student tables and no dependency overrides."""
    with SessionLocal() as db:
        db.execute(text(f"TRUNCATE {USER_TABLES} RESTART IDENTITY CASCADE"))
        db.commit()
    app.dependency_overrides.clear()
    clear_rate_limits()  # each test starts with fresh login and tutor counters
    yield TestClient(app)
    app.dependency_overrides.clear()


# --- Helpers ----------------------------------------------------------------

def signup(client: TestClient, email: str = "asha@example.com", name: str = "Asha") -> dict:
    """Create a student and return the Authorization header for them."""
    response = client.post("/auth/signup", json={"name": name, "email": email, "password": "Password@123"})
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def make_admin(client: TestClient, email: str = "admin@example.com") -> dict:
    """Create an admin directly in the database and log in as them."""
    with SessionLocal() as db:
        db.add(User(name="Admin", email=email, password_hash=hash_password("Password@123"), is_admin=True))
        db.commit()
    response = client.post("/auth/login", json={"email": email, "password": "Password@123"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


class FakeLLM:
    """Stands in for Claude or Ollama. Records what it was asked."""

    name = "fake"

    def __init__(self, answer: str = "An emergency fund is money kept aside for urgent, unplanned costs.") -> None:
        self.answer = answer
        self.calls: list[tuple[str, str]] = []

    def generate(self, system: str, prompt: str) -> str:
        self.calls.append((system, prompt))
        return self.answer


class BrokenLLM:
    """An LLM whose API is down."""

    name = "broken"

    def __init__(self) -> None:
        self.calls = 0

    def generate(self, system: str, prompt: str) -> str:
        self.calls += 1
        raise LLMUnavailable("simulated network failure")


def use_llm(provider) -> None:
    """Make the tutor route use `provider` (or None for LLM_PROVIDER=none)."""
    app.dependency_overrides[get_llm_provider] = lambda: provider
