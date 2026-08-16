from app.services.analyzers.image_analyzer import ImageAnalyzer


def test_all_images_missing_alt_flagged(bad_html_page):
    findings = ImageAnalyzer().analyze(bad_html_page)
    missing_alt = next(f for f in findings if f.issue_type == "missing_alt_text")
    assert missing_alt.meta["missing_count"] == 2
    assert missing_alt.meta["total_images"] == 2
    assert missing_alt.severity == "critical"


def test_well_formed_images_pass(good_html_page):
    findings = ImageAnalyzer().analyze(good_html_page)
    missing_alt = [f for f in findings if f.issue_type == "missing_alt_text"]
    assert missing_alt == []


def test_images_without_dimensions_flagged(bad_html_page):
    findings = ImageAnalyzer().analyze(bad_html_page)
    types = {f.issue_type for f in findings}
    assert "missing_image_dimensions" in types
