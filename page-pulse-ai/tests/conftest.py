import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.services.analyzers.base import FetchedPage


@pytest.fixture
def in_memory_db():
    """A fresh in-memory SQLite DB per test -- fast, isolated, no cleanup needed."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()


@pytest.fixture
def good_html_page() -> FetchedPage:
    html = """
    <html>
      <head>
        <title>A Well-Optimized Page Title For SEO</title>
        <meta name="description" content="This is a well-written meta description that sits comfortably within the ideal 70 to 160 character range for search engines.">
        <link rel="canonical" href="https://example.com/">
        <meta property="og:title" content="Example">
        <meta property="og:description" content="Example description">
        <meta property="og:image" content="https://example.com/img.png">
        <meta name="viewport" content="width=device-width, initial-scale=1">
      </head>
      <body>
        <h1>Main Heading</h1>
        <h2>Subheading</h2>
        <img src="a.png" alt="A descriptive alt text" width="100" height="100" loading="lazy">
      </body>
    </html>
    """
    return FetchedPage(url="https://example.com/", status_code=200, html=html, load_time_ms=120)


@pytest.fixture
def bad_html_page() -> FetchedPage:
    html = """
    <html>
      <head></head>
      <body>
        <h2>No H1 here</h2>
        <img src="a.png">
        <img src="b.png">
      </body>
    </html>
    """
    return FetchedPage(url="http://example.com/bad", status_code=200, html=html, load_time_ms=900)
