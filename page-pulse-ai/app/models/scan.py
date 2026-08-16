import enum
from datetime import datetime

from sqlalchemy import (
    Column, String, DateTime, Integer, Float, ForeignKey, Enum, Text, JSON
)
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.user import gen_uuid


class ScanStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class IssueSeverity(str, enum.Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class Scan(Base):
    """
    One Scan = one analysis run against a root URL. May cover multiple
    Pages if sitemap-based crawling is enabled.
    """
    __tablename__ = "scans"

    id = Column(String, primary_key=True, default=gen_uuid)
    owner_id = Column(String, ForeignKey("users.id"), nullable=True)  # nullable = anonymous scans allowed
    root_url = Column(String, nullable=False, index=True)
    status = Column(Enum(ScanStatus), default=ScanStatus.PENDING, index=True)
    progress_percent = Column(Integer, default=0)
    device = Column(String, default="desktop")  # "desktop" | "mobile"

    overall_score = Column(Float, nullable=True)
    seo_score = Column(Float, nullable=True)
    performance_score = Column(Float, nullable=True)
    accessibility_score = Column(Float, nullable=True)
    best_practices_score = Column(Float, nullable=True)

    pages_scanned = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    owner = relationship("User", back_populates="scans")
    pages = relationship("Page", back_populates="scan", cascade="all, delete-orphan")
    issues = relationship("Issue", back_populates="scan", cascade="all, delete-orphan")


class Page(Base):
    """A single crawled page within a Scan (supports multi-page crawling)."""
    __tablename__ = "pages"

    id = Column(String, primary_key=True, default=gen_uuid)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=False, index=True)
    url = Column(String, nullable=False)
    status_code = Column(Integer, nullable=True)
    title = Column(String, nullable=True)
    meta_description = Column(String, nullable=True)
    load_time_ms = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    h1_count = Column(Integer, nullable=True)
    image_count = Column(Integer, nullable=True)
    images_missing_alt = Column(Integer, nullable=True)
    broken_links_count = Column(Integer, nullable=True)

    scan = relationship("Scan", back_populates="pages")


class Issue(Base):
    """
    A single normalized finding, e.g. "missing meta description on /about".
    Normalizing issues (instead of dumping a JSON blob) is what lets you
    query things like "show me every CRITICAL issue across all scans of
    type MISSING_ALT_TAG" -- a real relational-design win.
    """
    __tablename__ = "issues"

    id = Column(String, primary_key=True, default=gen_uuid)
    scan_id = Column(String, ForeignKey("scans.id"), nullable=False, index=True)
    page_url = Column(String, nullable=True)
    category = Column(String, nullable=False, index=True)   # e.g. "seo", "accessibility", "performance", "links"
    issue_type = Column(String, nullable=False, index=True)  # e.g. "missing_meta_description"
    severity = Column(Enum(IssueSeverity), nullable=False, index=True)
    message = Column(String, nullable=False)
    recommendation = Column(Text, nullable=True)
    meta = Column(JSON, nullable=True)  # arbitrary structured detail (e.g. offending link, alt text)

    scan = relationship("Scan", back_populates="issues")
