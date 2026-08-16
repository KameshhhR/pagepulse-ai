"""
PDF export. Uses reportlab (pure Python, no headless-browser dependency)
so report generation stays fast and doesn't need Chromium in the container.
"""
import io
from typing import TYPE_CHECKING

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

# Import only for type checkers (mypy/IDEs) -- avoids a hard runtime
# dependency on SQLAlchemy models here, so this module can be unit-tested
# with plain duck-typed objects (see tests/test_pdf_report.py).
if TYPE_CHECKING:
    from app.models.scan import Scan, Issue

SEVERITY_COLORS = {
    "critical": colors.HexColor("#dc2626"),
    "warning": colors.HexColor("#d97706"),
    "info": colors.HexColor("#2563eb"),
}


def generate_pdf_report(scan: "Scan", issues: "list[Issue]", ai_summary: str) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleStyle", parent=styles["Title"], fontSize=22)
    h2 = styles["Heading2"]
    body = styles["BodyText"]

    story = [
        Paragraph("Page Pulse AI — Website Health Report", title_style),
        Spacer(1, 6),
        Paragraph(f"<b>URL:</b> {scan.root_url}", body),
        Paragraph(f"<b>Scan date:</b> {scan.completed_at}", body),
        Paragraph(f"<b>Pages scanned:</b> {scan.pages_scanned}", body),
        Spacer(1, 16),
        Paragraph("Scores", h2),
    ]

    score_table_data = [
        ["Category", "Score", "Grade"],
        ["Overall", f"{scan.overall_score}", _grade(scan.overall_score)],
        ["SEO", f"{scan.seo_score}", _grade(scan.seo_score)],
        ["Performance", f"{scan.performance_score}", _grade(scan.performance_score)],
        ["Accessibility", f"{scan.accessibility_score}", _grade(scan.accessibility_score)],
        ["Best Practices", f"{scan.best_practices_score}", _grade(scan.best_practices_score)],
    ]
    table = Table(score_table_data, colWidths=[6 * cm, 4 * cm, 4 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
    ]))
    story += [table, Spacer(1, 20)]

    story.append(Paragraph("AI-Generated Recommendations", h2))
    for line in ai_summary.split("\n"):
        if line.strip():
            story.append(Paragraph(line.replace("**", ""), body))
    story.append(Spacer(1, 20))

    story.append(Paragraph(f"Issues Found ({len(issues)})", h2))
    for issue in sorted(issues, key=lambda i: {"critical": 0, "warning": 1, "info": 2}[i.severity.value]):
        color = SEVERITY_COLORS.get(issue.severity.value, colors.black)
        story.append(Paragraph(
            f'<font color="{color.hexval()}"><b>[{issue.severity.value.upper()}]</b></font> '
            f"{issue.message}", body
        ))
        if issue.recommendation:
            story.append(Paragraph(f"<i>Fix:</i> {issue.recommendation}", body))
        story.append(Spacer(1, 6))

    doc.build(story)
    buffer.seek(0)
    return buffer.read()


def _grade(score: float | None) -> str:
    if score is None:
        return "-"
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 50:
        return "C"
    if score >= 30:
        return "D"
    return "F"
