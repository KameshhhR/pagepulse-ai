"""
Database engine + session management.

Using SQLAlchemy Core/ORM (not raw SQL) so swapping SQLite -> Postgres is a
one-line env var change with zero code changes elsewhere in the app.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import get_settings

settings = get_settings()


def _normalize_database_url(url: str) -> str:
    """
    Render/Railway/Heroku-style managed Postgres URLs come back as
    'postgres://...' or 'postgresql://...', but SQLAlchemy needs the
    explicit driver in the scheme: 'postgresql+psycopg2://...'.
    Normalizing here means no manual edits are needed when pasting a
    platform-generated DATABASE_URL into environment variables.
    """
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg2://", 1)
    if url.startswith("postgresql://") and "+psycopg2" not in url:
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


DATABASE_URL = _normalize_database_url(settings.DATABASE_URL)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Create tables. In production, prefer Alembic migrations instead."""
    from app.models import user, scan  # noqa: F401 (ensure models are registered)
    Base.metadata.create_all(bind=engine)
