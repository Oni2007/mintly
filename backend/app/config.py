"""Application settings, read from environment variables (see .env.example)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# The JWT secret used when none is configured. Fine for a laptop demo, never for a
# real deployment. main.py logs a warning when this value is still in use.
DEV_JWT_SECRET = "dev-only-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Database ---------------------------------------------------------
    database_url: str = "postgresql+psycopg://mintly:mintly@db:5432/mintly"

    # --- Auth -------------------------------------------------------------
    jwt_secret: str = DEV_JWT_SECRET
    jwt_expire_minutes: int = 60 * 24  # one day: long enough for a demo session

    # --- LLM (the "generation" half of RAG) -------------------------------
    llm_provider: str = "none"  # anthropic | ollama | none
    llm_model: str = "claude-haiku-5-5"
    anthropic_api_key: str = ""
    ollama_url: str = "http://host.docker.internal:11434"

    # --- Retrieval (the "retrieval" half of RAG) --------------------------
    # A question is answered only when its best chunk has at least this cosine
    # similarity. We started at 0.55 and raised it to 0.70 after measuring with
    # scripts/tutor_eval.py (see "Choosing the tutor threshold" in README.md).
    tutor_min_similarity: float = 0.70
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    # true = print every tutor step (chunks found, prompt sent, LLM reply) to the backend log.
    tutor_trace: bool = False
    embedding_cache_dir: str = "/models"

    # --- Content and misc -------------------------------------------------
    content_dir: str = "/content"
    app_timezone: str = "Asia/Kolkata"  # streak days follow the Indian calendar day
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def provider(self) -> str:
        """LLM_PROVIDER, normalised. Anything unknown counts as 'none'."""
        value = (self.llm_provider or "").strip().lower()
        return value if value in {"anthropic", "ollama"} else "none"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
