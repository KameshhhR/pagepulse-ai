from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import get_settings
from app.services.analyzers.base import BaseAnalyzer, Finding, FetchedPage

settings = get_settings()


class TechnicalSEOAnalyzer(BaseAnalyzer):
    """
    Site-level technical checks that real tools (Ahrefs, Screaming Frog)
    treat as foundational: robots.txt, sitemap.xml, HTTPS, mobile viewport.
    """
    category = "technical"

    def analyze(self, page: FetchedPage) -> list[Finding]:
        findings: list[Finding] = []
        parsed = urlparse(page.url)
        origin = f"{parsed.scheme}://{parsed.netloc}"

        findings += self._check_https(parsed)
        findings += self._check_viewport(page.html)
        findings += self._check_robots_and_sitemap(origin)
        return findings

    def _check_https(self, parsed) -> list[Finding]:
        if parsed.scheme != "https":
            return [Finding(
                self.category, "not_https", "critical",
                "Site is not served over HTTPS.",
                "Migrate to HTTPS. It's a direct Google ranking signal and required for user trust."
            )]
        return []

    def _check_viewport(self, html: str) -> list[Finding]:
        soup = BeautifulSoup(html, "html.parser")
        if not soup.find("meta", attrs={"name": "viewport"}):
            return [Finding(
                self.category, "missing_viewport_meta", "critical",
                "No mobile viewport meta tag found.",
                'Add <meta name="viewport" content="width=device-width, initial-scale=1"> '
                "for correct mobile rendering."
            )]
        return []

    def _check_robots_and_sitemap(self, origin: str) -> list[Finding]:
        findings = []
        try:
            with httpx.Client(timeout=settings.REQUEST_TIMEOUT_SECONDS,
                               headers={"User-Agent": settings.USER_AGENT}) as client:
                robots_resp = client.get(f"{origin}/robots.txt")
                if robots_resp.status_code != 200:
                    findings.append(Finding(
                        self.category, "missing_robots_txt", "warning",
                        "No robots.txt found at site root.",
                        "Add a robots.txt file to guide search-engine crawlers explicitly."
                    ))

                sitemap_resp = client.get(f"{origin}/sitemap.xml")
                if sitemap_resp.status_code != 200:
                    findings.append(Finding(
                        self.category, "missing_sitemap_xml", "warning",
                        "No sitemap.xml found at site root.",
                        "Add an XML sitemap and submit it to Google Search Console to improve crawl coverage."
                    ))
        except httpx.RequestError:
            findings.append(Finding(
                self.category, "robots_sitemap_check_failed", "info",
                "Could not verify robots.txt / sitemap.xml (network error).",
                "Manually verify these files are reachable at your domain root."
            ))
        return findings
