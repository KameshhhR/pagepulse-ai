from app.services.analyzers.seo_analyzer import SEOAnalyzer


def test_well_optimized_page_has_no_critical_seo_findings(good_html_page):
    findings = SEOAnalyzer().analyze(good_html_page)
    critical = [f for f in findings if f.severity == "critical"]
    assert critical == []


def test_missing_title_is_flagged_critical(bad_html_page):
    findings = SEOAnalyzer().analyze(bad_html_page)
    types = {f.issue_type for f in findings}
    assert "missing_title" in types
    missing_title = next(f for f in findings if f.issue_type == "missing_title")
    assert missing_title.severity == "critical"


def test_missing_h1_is_flagged(bad_html_page):
    findings = SEOAnalyzer().analyze(bad_html_page)
    types = {f.issue_type for f in findings}
    assert "missing_h1" in types


def test_missing_meta_description_is_flagged(bad_html_page):
    findings = SEOAnalyzer().analyze(bad_html_page)
    types = {f.issue_type for f in findings}
    assert "missing_meta_description" in types


def test_multiple_h1_flagged_as_warning():
    from app.services.analyzers.base import FetchedPage
    html = "<html><head><title>%s</title></head><body><h1>One</h1><h1>Two</h1></body></html>" % ("x" * 40)
    page = FetchedPage(url="http://x.com", status_code=200, html=html, load_time_ms=100)
    findings = SEOAnalyzer().analyze(page)
    multi_h1 = [f for f in findings if f.issue_type == "multiple_h1"]
    assert len(multi_h1) == 1
    assert multi_h1[0].severity == "warning"
