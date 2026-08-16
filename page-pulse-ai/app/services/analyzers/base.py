"""
Every analyzer implements the same interface: given a fetched page (HTML +
metadata), return a list of Finding objects. The orchestrator doesn't know
or care how each analyzer works internally -- this is the Strategy pattern,
and it's what makes adding a 26th check a 1-file change instead of a
refactor of the orchestrator.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Finding:
    category: str          # "seo" | "accessibility" | "performance" | "links" | "technical"
    issue_type: str        # machine-readable slug, e.g. "missing_meta_description"
    severity: str          # "critical" | "warning" | "info"
    message: str           # human-readable summary
    recommendation: str    # what to do about it
    meta: dict = field(default_factory=dict)


@dataclass
class FetchedPage:
    """Everything an analyzer needs about one crawled page."""
    url: str
    status_code: int
    html: str
    load_time_ms: int
    headers: dict = field(default_factory=dict)


class BaseAnalyzer(ABC):
    category: str = "generic"

    @abstractmethod
    def analyze(self, page: FetchedPage) -> list[Finding]:
        ...
