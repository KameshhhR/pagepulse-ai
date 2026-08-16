from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_optional_user
from app.core.rate_limit import rate_limit_dependency
from app.database import get_db
from app.models.user import User
from app.repositories import scan_repository
from app.schemas.schemas import (
    ScanCreateRequest, ScanStatusOut, ScanResultOut, ScanHistoryItem, TrendPoint
)
from app.services.job_queue import job_queue

router = APIRouter(prefix="/api/v1/scans", tags=["scans"], dependencies=[Depends(rate_limit_dependency)])


@router.post("", response_model=ScanStatusOut, status_code=status.HTTP_202_ACCEPTED)
async def create_scan(
    payload: ScanCreateRequest,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """
    Creates a scan record and enqueues background analysis. Returns
    immediately with status=PENDING (HTTP 202 Accepted -- the correct
    status code for "request accepted, processing not yet complete").
    Anonymous scans are allowed (owner_id=None) to keep the demo frictionless.
    """
    scan = scan_repository.create_scan(
        db, root_url=str(payload.url), owner_id=current_user.id if current_user else None,
        device=payload.device,
    )
    await job_queue.enqueue_scan(scan.id, str(payload.url))
    return scan


@router.get("/{scan_id}/status", response_model=ScanStatusOut)
def get_scan_status(scan_id: str, db: Session = Depends(get_db)):
    scan = scan_repository.get_scan(db, scan_id)
    if not scan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    return scan


@router.get("/{scan_id}", response_model=ScanResultOut)
def get_scan_result(scan_id: str, db: Session = Depends(get_db)):
    scan = scan_repository.get_scan(db, scan_id)
    if not scan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    scan.issues = scan_repository.get_issues_for_scan(db, scan_id)  # type: ignore[attr-defined]
    return scan


@router.get("", response_model=list[ScanHistoryItem])
def list_scan_history(
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_user),
):
    if not current_user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login required to view scan history")
    return scan_repository.list_scans_for_owner(db, current_user.id, limit, offset)


@router.get("/trend/{root_url:path}", response_model=list[TrendPoint])
def get_trend(
    root_url: str,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
):
    """Historical score trend for a URL -- the #1 differentiator vs a one-shot analyzer."""
    scans = scan_repository.get_score_trend(db, root_url, current_user.id if current_user else None)
    return [TrendPoint(scan_id=s.id, date=s.created_at, overall_score=s.overall_score) for s in scans]
