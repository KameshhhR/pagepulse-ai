from app.services.pdf_report import generate_pdf_report


class _FakeSeverity:
    def __init__(self, value):
        self.value = value


class _FakeIssue:
    def __init__(self, category, severity, message, recommendation):
        self.category = category
        self.severity = _FakeSeverity(severity)
        self.message = message
        self.recommendation = recommendation


class _FakeScan:
    root_url = "https://example.com"
    completed_at = "2026-08-16"
    pages_scanned = 5
    overall_score = 79.8
    seo_score = 51.0
    performance_score = 93.0
    accessibility_score = 85.0
    best_practices_score = 100.0


def test_pdf_report_generates_valid_pdf_bytes():
    issues = [
        _FakeIssue("seo", "critical", "Page has no title tag.", "Add a descriptive title."),
        _FakeIssue("accessibility", "critical", "2 images missing alt text.", "Add alt attributes."),
    ]
    pdf_bytes = generate_pdf_report(_FakeScan(), issues, "Fix critical issues first.")

    assert pdf_bytes[:4] == b"%PDF"
    assert len(pdf_bytes) > 500  # sanity check it's not an empty/broken doc


def test_pdf_report_handles_zero_issues():
    pdf_bytes = generate_pdf_report(_FakeScan(), [], "No issues found -- great job!")
    assert pdf_bytes[:4] == b"%PDF"
