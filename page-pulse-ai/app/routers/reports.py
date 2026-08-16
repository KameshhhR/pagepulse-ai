from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.scan import ScanStatus
from app.repositories import scan_repository
from app.services.ai_recommendations import generate_recommendations
from app.services.pdf_report import generate_pdf_report

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.get("/{scan_id}/pdf")
def download_pdf_report(scan_id: str, db: Session = Depends(get_db)):
    scan = scan_repository.get_scan(db, scan_id)
    if not scan:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Scan not found")
    if scan.status != ScanStatus.COMPLETED:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Scan is {scan.status.value}, not ready for export")

    issues = scan_repository.get_issues_for_scan(db, scan_id)
    findings_for_ai = [
        type("F", (), {"category": i.category, "severity": i.severity.value,
                        "message": i.message, "recommendation": i.recommendation or ""})
        for i in issues
    ]
    ai_summary = generate_recommendations(findings_for_ai)  # type: ignore[arg-type]

    pdf_bytes = generate_pdf_report(scan, issues, ai_summary)
    filename = f"page-pulse-report-{scan_id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
