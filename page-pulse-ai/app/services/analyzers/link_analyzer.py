import asyncio
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import get_settings
from app.services.analyzers.base import BaseAnalyzer, Finding, FetchedPage

settings = get_settings()

# Cap concurrent outbound link checks so a page with 500 links doesn't
# hammer the target site or exhaust our own connection pool.
_MAX_CONCURRENT_LINK_CHECKS = 10
_MAX_LINKS_CHECKED_PER_PAGE = 40


class LinkAnalyzer(BaseAnalyzer):
    category = "links"

    def analyze(self, page: FetchedPage) -> list[Finding]:
        """
        Synchronous entry point required by the BaseAnalyzer interface;
        internally runs the async broken-link check.
        """
        return asyncio.run(self._analyze_async(page))

    async def _analyze_async(self, page: FetchedPage) -> list[Finding]:
        soup = BeautifulSoup(page.html, "html.parser")
        links = self._extract_links(soup, page.url)

        if not links:
            return []

        broken = await self._check_links(links[:_MAX_LINKS_CHECKED_PER_PAGE])
        if not broken:
            return []

        return [Finding(
            self.category, "broken_link", "critical",
            f"{len(broken)} broken link(s) found on the page.",
            "Fix or remove broken links -- they hurt both user experience and SEO crawl budget.",
            {"broken_links": broken}
        )]

    def _extract_links(self, soup, base_url: str) -> list[str]:
        hrefs = set()
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.startswith(("mailto:", "tel:", "javascript:", "#")):
                continue
            hrefs.add(urljoin(base_url, href))
        return list(hrefs)

    async def _check_links(self, links: list[str]) -> list[dict]:
        semaphore = asyncio.Semaphore(_MAX_CONCURRENT_LINK_CHECKS)
        broken = []

        async with httpx.AsyncClient(
            timeout=settings.REQUEST_TIMEOUT_SECONDS,
            headers={"User-Agent": settings.USER_AGENT},
            follow_redirects=True,
        ) as client:

            async def check(url: str):
                async with semaphore:
                    try:
                        # HEAD first (cheap); fall back to GET since some
                        # servers reject HEAD requests.
                        resp = await client.head(url)
                        if resp.status_code >= 400:
                            resp = await client.get(url)
                        if resp.status_code >= 400:
                            broken.append({"url": url, "status_code": resp.status_code})
                    except httpx.RequestError as exc:
                        broken.append({"url": url, "status_code": None, "error": str(exc)})

            await asyncio.gather(*(check(link) for link in links))

        return broken
