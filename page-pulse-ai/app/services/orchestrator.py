"""
The orchestrator is the single place that knows the *shape* of a scan:
crawl -> analyze each page concurrently -> aggregate -> score -> persist ->
notify. Individual analyzers and the crawler know nothing about each other
or about the database -- this is what keeps the system testable and lets
you add analyzer #26 without touching this file.
"""
import asyncio
from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.logging_config import get_logger
from app.models.scan import Scan, Page, Issue, ScanStatus, IssueSeverity
from app.services.analyzers.base import FetchedPage, Finding
from app.services.analyzers.seo_analyzer import SEOAnalyzer
from app.services.analyzers.image_analyzer import ImageAnalyzer
from app.services.analyzers.link_analyzer import LinkAnalyzer
from app.services.analyzers.technical_seo_analyzer import TechnicalSEOAnalyzer
from app.services.crawler import discover_urls, fetch_page
from app.services.scoring import compute_scores
from app.websocket_manager import ws_manager

settings = get_settings()
logger = get_logger(__name__)

# Order matters only for readability; each analyzer is independent.
ANALYZERS = [SEOAnalyzer(), ImageAnalyzer(), TechnicalSEOAnalyzer(), LinkAnalyzer()]


async def run_scan(scan_id: str, root_url: str, db_session_factory, multi_page: bool = True):
    """
    Entry point invoked by the job queue (see services/job_queue.py).
    `db_session_factory` is passed in rather than importing SessionLocal
    directly, which keeps this function trivially testable with a fake
    session factory.
    """
    db: Session = db_session_factory()
    try:
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            logger.error("Scan not found", extra={"scan_id": scan_id})
            return

        scan.status = ScanStatus.RUNNING
        scan.started_at = datetime.utcnow()
        db.commit()
        await ws_manager.broadcast(scan_id, {"status": "running", "progress": 0})

        async with httpx.AsyncClient(
            headers={"User-Agent": settings.USER_AGENT}, follow_redirects=True
        ) as client:
            max_pages = settings.MAX_PAGES_PER_SCAN if multi_page else 1
            urls = await discover_urls(client, root_url, max_pages) or [root_url]

            all_findings: list[Finding] = []
            total = len(urls)

            for i, url in enumerate(urls, 1):
                page = await fetch_page(client, url)
                if page and page.html:
                    page_findings = await _run_analyzers(page)
                    all_findings.extend(page_findings)
                    _persist_page(db, scan_id, page, page_findings)

                progress = int((i / total) * 100)
                scan.progress_percent = progress
                scan.pages_scanned = i
                db.commit()
                await ws_manager.broadcast(
                    scan_id, {"status": "running", "progress": progress, "current_url": url}
                )

            scores = compute_scores(all_findings)
            scan.overall_score = scores["overall"]
            scan.seo_score = scores["seo"]
            scan.performance_score = scores["performance"]
            scan.accessibility_score = scores["accessibility"]
            scan.best_practices_score = scores["technical"]
            scan.status = ScanStatus.COMPLETED
            scan.completed_at = datetime.utcnow()
            _persist_issues(db, scan_id, all_findings)
            db.commit()

            await ws_manager.broadcast(scan_id, {
                "status": "completed", "progress": 100, "overall_score": scores["overall"]
            })
            logger.info("Scan completed", extra={"scan_id": scan_id, "url": root_url})

    except Exception as exc:  # noqa: BLE001 - top-level job boundary, must not crash the worker
        db.rollback()
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if scan:
            scan.status = ScanStatus.FAILED
            scan.error_message = str(exc)
            db.commit()
        await ws_manager.broadcast(scan_id, {"status": "failed", "error": str(exc)})
        logger.exception("Scan failed", extra={"scan_id": scan_id})
    finally:
        db.close()


async def _run_analyzers(page: FetchedPage) -> list[Finding]:
    """Runs all analyzers concurrently for a single page (independent I/O-bound checks)."""
    loop = asyncio.get_event_loop()

    async def run_one(analyzer):
        # LinkAnalyzer.analyze is itself async-driven internally but exposes
        # a sync interface via asyncio.run(), so we offload it to a thread
        # to avoid nested event loop conflicts.
        return await loop.run_in_executor(None, analyzer.analyze, page)

    results = await asyncio.gather(*(run_one(a) for a in ANALYZERS))
    return [f for group in results for f in group]


def _persist_page(db: Session, scan_id: str, page: FetchedPage, findings: list[Finding]):
    image_findings = [f for f in findings if f.issue_type == "missing_alt_text"]
    link_findings = [f for f in findings if f.issue_type == "broken_link"]

    db_page = Page(
        scan_id=scan_id,
        url=page.url,
        status_code=page.status_code,
        load_time_ms=page.load_time_ms,
        images_missing_alt=image_findings[0].meta.get("missing_count") if image_findings else 0,
        broken_links_count=len(link_findings[0].meta.get("broken_links", [])) if link_findings else 0,
    )
    db.add(db_page)


def _persist_issues(db: Session, scan_id: str, findings: list[Finding]):
    for f in findings:
        db.add(Issue(
            scan_id=scan_id,
            category=f.category,
            issue_type=f.issue_type,
            severity=IssueSeverity(f.severity),
            message=f.message,
            recommendation=f.recommendation,
            meta=f.meta,
        ))
