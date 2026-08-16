from app.services.analyzers.base import Finding
from app.services.scoring import compute_scores, grade_for_score


def test_no_findings_yields_perfect_scores():
    scores = compute_scores([])
    assert scores["overall"] == 100.0
    assert scores["seo"] == 100.0


def test_critical_finding_reduces_category_score():
    findings = [Finding("seo", "missing_title", "critical", "msg", "fix")]
    scores = compute_scores(findings)
    assert scores["seo"] == 85.0  # 100 - 15
    assert scores["overall"] < 100.0


def test_score_never_goes_below_zero():
    findings = [Finding("seo", "x", "critical", "msg", "fix") for _ in range(20)]
    scores = compute_scores(findings)
    assert scores["seo"] == 0.0


def test_grade_boundaries():
    assert grade_for_score(95) == "A"
    assert grade_for_score(80) == "B"
    assert grade_for_score(60) == "C"
    assert grade_for_score(35) == "D"
    assert grade_for_score(10) == "F"
