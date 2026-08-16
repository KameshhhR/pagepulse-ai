"""
Celery worker entry point. Only imported/used when
JOB_QUEUE_BACKEND=celery. Run with:

    celery -A app.worker worker --loglevel=info --concurrency=4

Add more machines running the same command to scale scan throughput
horizontally -- the API layer doesn't change at all.
"""
import asyncio

from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "page_pulse_ai",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)


@celery_app.task(name="app.worker.run_scan_task", bind=True, max_retries=2)
def run_scan_task(self, scan_id: str, root_url: str):
    from app.database import SessionLocal
    from app.services.orchestrator import run_scan

    # Celery tasks are sync; the orchestrator is async, so we bridge here.
    asyncio.run(run_scan(scan_id, root_url, SessionLocal))
