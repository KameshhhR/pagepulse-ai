from app.models.scan import ScanStatus
from app.repositories import scan_repository


def test_create_scan_defaults_to_pending(in_memory_db):
    scan = scan_repository.create_scan(in_memory_db, "https://example.com", owner_id=None, device="desktop")
    assert scan.status == ScanStatus.PENDING
    assert scan.progress_percent == 0


def test_get_scan_returns_none_for_unknown_id(in_memory_db):
    assert scan_repository.get_scan(in_memory_db, "does-not-exist") is None


def test_score_trend_only_includes_completed_scans(in_memory_db):
    s1 = scan_repository.create_scan(in_memory_db, "https://example.com", None, "desktop")
    s1.status = ScanStatus.COMPLETED
    s1.overall_score = 72.0
    in_memory_db.commit()

    scan_repository.create_scan(in_memory_db, "https://example.com", None, "desktop")  # still pending

    trend = scan_repository.get_score_trend(in_memory_db, "https://example.com", owner_id=None)
    assert len(trend) == 1
    assert trend[0].overall_score == 72.0
