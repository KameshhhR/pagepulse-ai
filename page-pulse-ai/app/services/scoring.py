"""
Turns a flat list of Findings into category scores (0-100) and an overall
weighted score, the same shape Lighthouse reports use. Kept as pure
functions with no I/O so it's trivially unit-testable.
"""
from app.services.analyzers.base import Finding

SEVERITY_PENALTY = {
    "critical": 15,
    "warning": 7,
    "info": 2,
}

CATEGORY_WEIGHTS = {
    "seo": 0.30,
    "accessibility": 0.25,
    "performance": 0.25,
    "technical": 0.15,
    "links": 0.05,
}


def _category_score(findings: list[Finding], category: str) -> float:
    relevant = [f for f in findings if f.category == category]
    score = 100.0
    for f in relevant:
        score -= SEVERITY_PENALTY.get(f.severity, 2)
    return max(0.0, round(score, 1))


def compute_scores(findings: list[Finding]) -> dict:
    scores = {cat: _category_score(findings, cat) for cat in CATEGORY_WEIGHTS}

    overall = sum(scores[cat] * weight for cat, weight in CATEGORY_WEIGHTS.items())
    scores["overall"] = round(overall, 1)
    return scores


def grade_for_score(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 50:
        return "C"
    if score >= 30:
        return "D"
    return "F"
