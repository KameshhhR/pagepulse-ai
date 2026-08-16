"""
Discovers which URLs to scan beyond the single root page.

Strategy: try sitemap.xml first (fast, authoritative, what real crawlers
prefer). If unavailable, fall back to following same-origin <a> links
found on the homepage, breadth-first, up to MAX_PAGES_PER_SCAN.
"""
import time
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree

import httpx
from bs4 import BeautifulSoup

from app.config import get_settings
from app.services.analyzers.base import FetchedPage

settings = get_settings()


async def fetch_page(client: httpx.AsyncClient, url: str) -> FetchedPage | None:
    start = time.perf_counter()
    try:
        resp = await client.get(url, timeout=settings.REQUEST_TIMEOUT_SECONDS)
        load_time_ms = int((time.perf_counter() - start) * 1000)
        return FetchedPage(
            url=url,
            status_code=resp.status_code,
            html=resp.text if resp.headers.get("content-type", "").startswith("text/html") else "",
            load_time_ms=load_time_ms,
            headers=dict(resp.headers),
        )
    except httpx.RequestError:
        return None


async def discover_urls(client: httpx.AsyncClient, root_url: str, max_pages: int) -> list[str]:
    parsed_root = urlparse(root_url)
    origin = f"{parsed_root.scheme}://{parsed_root.netloc}"

    urls = await _from_sitemap(client, origin, max_pages)
    if urls:
        return urls[:max_pages]

    return await _from_links(client, root_url, origin, max_pages)


async def _from_sitemap(client: httpx.AsyncClient, origin: str, max_pages: int) -> list[str]:
    try:
        resp = await client.get(f"{origin}/sitemap.xml", timeout=settings.REQUEST_TIMEOUT_SECONDS)
        if resp.status_code != 200:
            return []
        root = ElementTree.fromstring(resp.content)
        ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        locs = [loc.text for loc in root.findall(".//sm:loc", ns) if loc.text]
        return locs[:max_pages]
    except Exception:
        return []


async def _from_links(client: httpx.AsyncClient, root_url: str, origin: str, max_pages: int) -> list[str]:
    visited: set[str] = set()
    queue: list[str] = [root_url]
    discovered: list[str] = []

    while queue and len(discovered) < max_pages:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)

        page = await fetch_page(client, url)
        if not page or not page.html:
            continue

        discovered.append(url)
        soup = BeautifulSoup(page.html, "html.parser")
        for a in soup.find_all("a", href=True):
            link = urljoin(url, a["href"].split("#")[0])
            if link.startswith(origin) and link not in visited:
                queue.append(link)

    return discovered
