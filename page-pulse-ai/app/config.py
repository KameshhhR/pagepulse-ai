"""
Centralized application configuration.
Reads from environment variables / .env so the same code runs unchanged
across local dev, CI, and production (12-factor app principle).
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App ---
    APP_NAME: str = "Page Pulse AI"
    ENV: str = "development"          # development | staging | production
    DEBUG: bool = True

    # --- Database ---
    # Defaults to local SQLite so the project runs with zero external
    # services. Set DATABASE_URL to a Postgres DSN in production, e.g.
    # postgresql+psycopg2://user:pass@host:5432/pagepulse
    DATABASE_URL: str = "sqlite:///./pagepulse.db"

    # --- Auth ---
    JWT_SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h

    # --- Job queue ---
    # "inline"  -> asyncio-based in-process queue (zero setup, default)
    # "celery"  -> Celery + Redis/RabbitMQ broker (production/distributed)
    JOB_QUEUE_BACKEND: str = "inline"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    # --- Rate limiting ---
    RATE_LIMIT_REQUESTS: int = 30
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # --- Crawling ---
    MAX_PAGES_PER_SCAN: int = 15
    REQUEST_TIMEOUT_SECONDS: int = 10
    USER_AGENT: str = "PagePulseAI-Bot/1.0 (+https://github.com/your-username/page-pulse-ai)"

    # --- AI recommendations ---
    # If set, real LLM calls are made (OpenAI-compatible). If empty, the
    # rule-based / grounded-template engine is used instead so the project
    # runs fully offline out of the box.
    OPENAI_API_KEY: str = ""
    AI_MODEL: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
