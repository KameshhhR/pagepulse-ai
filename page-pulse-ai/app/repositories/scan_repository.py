"""
Repository layer: isolates SQLAlchemy query logic from route handlers.
Routers should never construct a raw `db.query(...)` themselves -- they
call a repository function. This makes it possible to unit-test business
logic against a fake repository, and to swap ORMs later without touching
routers.
"""
from sqlalchemy.orm import Session

from app.models.scan import Scan, Issue, ScanStatus


def create_scan(db: Session, root_url: str, owner_id: str | None, device: str) -> Scan:
    scan = Scan(root_url=root_url, owner_id=owner_id, device=device, status=ScanStatus.PENDING)
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


def get_scan(db: Session, scan_id: str) -> Scan | None:
    return db.query(Scan).filter(Scan.id == scan_id).first()


def get_issues_for_scan(db: Session, scan_id: str) -> list[Issue]:
    return db.query(Issue).filter(Issue.scan_id == scan_id).all()


def list_scans_for_owner(db: Session, owner_id: str, limit: int = 20, offset: int = 0) -> list[Scan]:
    return (
        db.query(Scan)
        .filter(Scan.owner_id == owner_id)
        .order_by(Scan.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def get_score_trend(db: Session, root_url: str, owner_id: str | None, limit: int = 30) -> list[Scan]:
    q = db.query(Scan).filter(Scan.root_url == root_url, Scan.status == ScanStatus.COMPLETED)
    if owner_id:
        q = q.filter(Scan.owner_id == owner_id)
    return q.order_by(Scan.created_at.asc()).limit(limit).all()
