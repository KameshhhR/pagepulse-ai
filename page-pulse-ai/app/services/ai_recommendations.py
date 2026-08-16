"""
AI-powered recommendation layer.

Design choice (worth explaining in interviews): instead of dumping raw
findings into an LLM prompt and hoping it doesn't hallucinate fixes, each
Finding already carries a grounded `recommendation` string written by the
analyzer that detected it (see analyzers/*.py). This module's job is to:

  1. Prioritize findings (highest-impact issues first).
  2. Synthesize them into a coherent, prioritized action plan.
  3. Optionally call an LLM to rewrite the plan in natural, persuasive
     language -- but the LLM is only asked to *rephrase already-grounded
     facts*, never to invent new technical claims. This is the core idea
     behind "grounded generation" / RAG-lite: the model elaborates on
     retrieved facts, it doesn't generate facts from scratch.

If OPENAI_API_KEY is unset, this runs fully offline using rule-based
templates -- so the project works out of the box with zero paid API keys.
"""
from app.config import get_settings
from app.services.analyzers.base import Finding

settings = get_settings()

_SEVERITY_ORDER = {"critical": 0, "warning": 1, "info": 2}


def prioritize(findings: list[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda f: _SEVERITY_ORDER.get(f.severity, 3))


def _offline_summary(findings: list[Finding]) -> str:
    if not findings:
        return "No issues detected. This page is in excellent shape."

    top = prioritize(findings)[:5]
    lines = ["Here are the highest-impact fixes for this site, in priority order:\n"]
    for i, f in enumerate(top, 1):
        lines.append(f"{i}. **[{f.severity.upper()}] {f.message}**\n   → {f.recommendation}")

    critical_count = sum(1 for f in findings if f.severity == "critical")
    if critical_count:
        lines.append(
            f"\nStart with the {critical_count} CRITICAL issue(s) above -- these have the "
            "largest effect on both search ranking and user experience."
        )
    return "\n".join(lines)


def _llm_summary(findings: list[Finding]) -> str:
    """
    Calls an OpenAI-compatible chat completion endpoint, grounding the
    prompt strictly in the findings we already computed. The model is
    explicitly instructed not to introduce new technical claims.
    """
    import httpx

    grounded_facts = "\n".join(
        f"- [{f.severity}] {f.category}: {f.message} (fix: {f.recommendation})"
        for f in prioritize(findings)[:10]
    )
    prompt = (
        "You are a senior web performance/SEO consultant. Using ONLY the facts "
        "below (do not invent additional issues), write a short, prioritized, "
        "friendly action plan for a non-technical site owner:\n\n"
        f"{grounded_facts}"
    )

    try:
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": settings.AI_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
            },
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception:
        # Never let an AI-provider outage break the report -- degrade
        # gracefully to the offline summary.
        return _offline_summary(findings)


def generate_recommendations(findings: list[Finding]) -> str:
    if settings.OPENAI_API_KEY:
        return _llm_summary(findings)
    return _offline_summary(findings)
