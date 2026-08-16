"""
ADVANCED FEATURE: Distributed-worker-ready job queue abstraction.

The rest of the app calls `job_queue.enqueue_scan(scan_id, url)` and never
knows or cares whether that job runs in-process or on a fleet of remote
Celery workers. That indirection is the actual engineering point here --
it's what lets you say in an interview: "the API layer and the worker
layer are decoupled; scaling scan throughput means adding worker
replicas, not touching the API."

Two backends are implemented:

  - "inline" (default): runs the scan as an asyncio background task in the
    same process. Zero external services required -- the whole project
    runs with `uvicorn app.main:app`. Fine for a portfolio demo / low
    volume.

  - "celery": enqueues onto a Celery app backed by Redis/RabbitMQ, so scan
    execution is horizontally scalable across many worker machines. This
    is what you'd flip to in production. See worker.py for the Celery
    task definition -- it calls the exact same `run_scan()` orchestrator
    function, so behavior is identical, only the execution/scaling model
    changes.

Swapping backends is a single environment variable: JOB_QUEUE_BACKEND.
"""
import asyncio

from app.config import get_settings
from app.core.logging_config import get_logger

settings = get_settings()
logger = get_logger(__name__)


class InlineJobQueue:
    """Runs jobs as asyncio tasks in the current process."""

    async def enqueue_scan(self, scan_id: str, root_url: str):
        from app.database import SessionLocal
        from app.services.orchestrator import run_scan

        # fire-and-forget: the HTTP response returns immediately with the
        # scan's PENDING status; the client polls or uses the WebSocket.
        asyncio.create_task(run_scan(scan_id, root_url, SessionLocal))
        logger.info("Enqueued scan (inline backend)", extra={"scan_id": scan_id})


class CeleryJobQueue:
    """
    Enqueues onto a real Celery broker for horizontal scaling.
    Requires `celery` + `redis` packages and a running worker
    (`celery -A app.worker worker --loglevel=info`).
    """

    def __init__(self):
        from app.worker import celery_app  # imported lazily; optional dependency
        self.celery_app = celery_app

    async def enqueue_scan(self, scan_id: str, root_url: str):
        self.celery_app.send_task("app.worker.run_scan_task", args=[scan_id, root_url])
        logger.info("Enqueued scan (celery backend)", extra={"scan_id": scan_id})


def get_job_queue():
    if settings.JOB_QUEUE_BACKEND == "celery":
        return CeleryJobQueue()
    return InlineJobQueue()


job_queue = get_job_queue()
