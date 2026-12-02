
from urllib.parse import urlparse
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.database.storage import get_cached_page, cache_page


USER_AGENT = "EvidenceResearchAgent/1.0 (educational research project)"


def allowed_url(url: str, allowed_domains: set[str]) -> bool:
    parsed = urlparse(url)

    if parsed.scheme != "https" or not parsed.hostname:
        return False

    host = parsed.hostname.lower()

    return any(
        host == domain or host.endswith("." + domain)
        for domain in allowed_domains
    )


def extract_clean_text(html: str, max_chars: int = 16000) -> str:
    """Extract readable page content while removing common boilerplate."""
    soup = BeautifulSoup(html, "html.parser")

    unwanted_selectors = [
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "noscript",
        "aside",
        "form",
        "[role='navigation']",
        "[aria-label='breadcrumb']",
        ".sidebar",
        "#sidebar",
        ".toc",
        ".table-of-contents",
    ]

    for selector in unwanted_selectors:
        for element in soup.select(selector):
            element.decompose()

    content = (
        soup.find("article")
        or soup.find("main")
        or soup.body
        or soup
    )

    text = " ".join(content.get_text(" ", strip=True).split())

    return text[:max_chars]


async def fetch_page(url: str, allowed_domains: set[str]) -> dict | None:
    if not allowed_url(url, allowed_domains):
        return None

    cached = get_cached_page(url)

    if cached:
        return {
            "url": url,
            "title": cached["title"],
            "text": cached["text"],
            "retrieved_at": cached["fetched_at"],
            "cached": True,
        }

    try:
        async with httpx.AsyncClient(
            timeout=settings.request_timeout_seconds,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            response = await client.get(url)
            response.raise_for_status()

            # Re-check redirects to avoid fetching outside the allowlist.
            if not allowed_url(str(response.url), allowed_domains):
                return None

            content_type = response.headers.get("content-type", "")

            if "text/html" not in content_type:
                return None

            soup = BeautifulSoup(response.text, "html.parser")

            title = (
                soup.title.get_text(" ", strip=True)
                if soup.title
                else str(response.url)
            )

            text = extract_clean_text(
                response.text,
                max_chars=settings.max_page_chars,
            )

            if len(text) < 150:
                return None

            cache_page(url, title, text)

            return {
                "url": url,
                "title": title,
                "text": text,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
                "cached": False,
            }

    except (httpx.HTTPError, ValueError):
        return None
