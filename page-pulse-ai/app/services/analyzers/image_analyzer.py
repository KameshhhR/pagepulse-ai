from bs4 import BeautifulSoup

from app.services.analyzers.base import BaseAnalyzer, Finding, FetchedPage


class ImageAnalyzer(BaseAnalyzer):
    category = "accessibility"

    def analyze(self, page: FetchedPage) -> list[Finding]:
        soup = BeautifulSoup(page.html, "html.parser")
        images = soup.find_all("img")
        findings: list[Finding] = []

        missing_alt = [img for img in images if not img.get("alt", "").strip()]
        if missing_alt:
            findings.append(Finding(
                self.category, "missing_alt_text", "critical",
                f"{len(missing_alt)} of {len(images)} images are missing alt text.",
                "Add descriptive alt attributes to every meaningful image for screen-reader "
                "accessibility and image-search SEO. Use alt=\"\" only for purely decorative images.",
                {"missing_count": len(missing_alt), "total_images": len(images),
                 "examples": [img.get("src", "unknown") for img in missing_alt[:5]]}
            ))

        no_dimensions = [img for img in images if not (img.get("width") and img.get("height"))]
        if no_dimensions:
            findings.append(Finding(
                "performance", "missing_image_dimensions", "warning",
                f"{len(no_dimensions)} images have no explicit width/height attributes.",
                "Set width/height (or aspect-ratio in CSS) on images to prevent layout shift (CLS).",
                {"count": len(no_dimensions)}
            ))

        lazy_missing = [img for img in images if img.get("loading") != "lazy"]
        if len(images) > 6 and lazy_missing:
            findings.append(Finding(
                "performance", "missing_lazy_loading", "info",
                f"{len(lazy_missing)} images are not using loading=\"lazy\".",
                "Add loading=\"lazy\" to below-the-fold images to improve initial page load performance.",
                {"count": len(lazy_missing)}
            ))

        return findings
