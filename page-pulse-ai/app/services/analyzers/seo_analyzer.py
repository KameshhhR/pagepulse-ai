from bs4 import BeautifulSoup

from app.services.analyzers.base import BaseAnalyzer, Finding, FetchedPage


class SEOAnalyzer(BaseAnalyzer):
    category = "seo"

    TITLE_MIN, TITLE_MAX = 30, 60
    META_MIN, META_MAX = 70, 160

    def analyze(self, page: FetchedPage) -> list[Finding]:
        findings: list[Finding] = []
        soup = BeautifulSoup(page.html, "html.parser")

        findings += self._check_title(soup)
        findings += self._check_meta_description(soup)
        findings += self._check_headings(soup)
        findings += self._check_canonical(soup)
        findings += self._check_open_graph(soup)
        return findings

    def _check_title(self, soup) -> list[Finding]:
        tag = soup.find("title")
        if not tag or not tag.text.strip():
            return [Finding(
                self.category, "missing_title", "critical",
                "Page has no <title> tag.",
                "Add a unique, descriptive <title> tag between 30-60 characters."
            )]
        length = len(tag.text.strip())
        if length < self.TITLE_MIN:
            return [Finding(
                self.category, "title_too_short", "warning",
                f"Title is only {length} characters.",
                f"Expand the title to {self.TITLE_MIN}-{self.TITLE_MAX} characters for better SERP visibility.",
                {"length": length}
            )]
        if length > self.TITLE_MAX:
            return [Finding(
                self.category, "title_too_long", "warning",
                f"Title is {length} characters and may be truncated in search results.",
                f"Shorten the title to under {self.TITLE_MAX} characters.",
                {"length": length}
            )]
        return []

    def _check_meta_description(self, soup) -> list[Finding]:
        tag = soup.find("meta", attrs={"name": "description"})
        content = tag.get("content", "").strip() if tag else ""
        if not content:
            return [Finding(
                self.category, "missing_meta_description", "critical",
                "Page has no meta description.",
                f"Add a meta description between {self.META_MIN}-{self.META_MAX} characters "
                "summarizing the page content to improve click-through rate."
            )]
        length = len(content)
        if length > self.META_MAX:
            return [Finding(
                self.category, "meta_description_too_long", "info",
                f"Meta description is {length} characters and may be truncated.",
                f"Trim to under {self.META_MAX} characters.",
                {"length": length}
            )]
        return []

    def _check_headings(self, soup) -> list[Finding]:
        findings = []
        h1s = soup.find_all("h1")
        if len(h1s) == 0:
            findings.append(Finding(
                self.category, "missing_h1", "critical",
                "Page has no <h1> heading.",
                "Add exactly one <h1> that describes the page's main topic."
            ))
        elif len(h1s) > 1:
            findings.append(Finding(
                self.category, "multiple_h1", "warning",
                f"Page has {len(h1s)} <h1> tags.",
                "Use a single <h1> per page; use <h2>/<h3> for subsections.",
                {"count": len(h1s)}
            ))

        # heading hierarchy sanity check (e.g. h1 -> h3 skipping h2)
        levels = [int(h.name[1]) for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])]
        for prev, curr in zip(levels, levels[1:]):
            if curr - prev > 1:
                findings.append(Finding(
                    self.category, "heading_hierarchy_skip", "info",
                    f"Heading level jumps from h{prev} to h{curr}, skipping a level.",
                    "Keep heading levels sequential for screen-reader/SEO clarity."
                ))
                break
        return findings

    def _check_canonical(self, soup) -> list[Finding]:
        if not soup.find("link", rel="canonical"):
            return [Finding(
                self.category, "missing_canonical", "info",
                "No canonical link tag found.",
                "Add <link rel=\"canonical\"> to prevent duplicate-content issues."
            )]
        return []

    def _check_open_graph(self, soup) -> list[Finding]:
        required = ["og:title", "og:description", "og:image"]
        present = {m.get("property") for m in soup.find_all("meta", property=True)}
        missing = [tag for tag in required if tag not in present]
        if missing:
            return [Finding(
                self.category, "missing_open_graph_tags", "info",
                f"Missing Open Graph tags: {', '.join(missing)}.",
                "Add Open Graph meta tags to control how the page appears when shared on social media.",
                {"missing": missing}
            )]
        return []
