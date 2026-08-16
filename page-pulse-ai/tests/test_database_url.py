from app.database import _normalize_database_url


def test_normalizes_bare_postgres_scheme():
    result = _normalize_database_url("postgres://user:pass@host:5432/db")
    assert result == "postgresql+psycopg2://user:pass@host:5432/db"


def test_normalizes_postgresql_scheme_without_driver():
    result = _normalize_database_url("postgresql://user:pass@host:5432/db")
    assert result == "postgresql+psycopg2://user:pass@host:5432/db"


def test_leaves_sqlite_url_unchanged():
    result = _normalize_database_url("sqlite:///./pagepulse.db")
    assert result == "sqlite:///./pagepulse.db"


def test_leaves_already_correct_url_unchanged():
    url = "postgresql+psycopg2://user:pass@host:5432/db"
    assert _normalize_database_url(url) == url
