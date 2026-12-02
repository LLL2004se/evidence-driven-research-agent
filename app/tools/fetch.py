
from urllib.parse import urlparse
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.database.storage import get_cached_page, cache_page


USER_AGENT = "EvidenceResearchAgent/1.0 (educational research project)"

UNWANTED_SELECTORS = [
    "script",
    "style",
    "nav",
    "footer",
    "header",
    "noscript",
    "aside",
    "form",
    "button",
    "svg",
    "iframe",
    "[role='navigation']",
    "[aria-label='breadcrumb']",
    "[aria-label='navigation']",
    ".sidebar",
    "#sidebar",
    ".toc",
    ".table-of-contents",
    ".feedback",
    ".feedback-section",
    ".metadata",
    ".page-actions",
    ".breadcrumb",
]

BOILERPLATE_PHRASES = [
    "skip to main content",
    "table of contents",
    "was this page helpful",
    "send feedback",
    "privacy policy",
    "terms of use",
    "all rights reserved",
    "related articles",
    "related links",
]


def allowed_url(url: str, allowed_domains: set[str]) -> bool:
    parsed = urlparse(url)

    if parsed.scheme != "https" or not parsed.hostname:
        return False

    host = parsed.hostname.lower()

    return any(
        host == domain or host.endswith("." + domain)
        for domain in allowed_domains
    )



def is_useful_content_block(element) -> bool:
    """Reject blocks dominated by navigation links or boilerplate."""
    text = element.get_text(" ", strip=True)
    normalized = text.lower()

    if len(text) < 40:
        return False

    if any(phrase in normalized for phrase in BOILERPLATE_PHRASES):
        return False

    links = element.find_all("a")
    words = text.split()

    # Reject individual navigation links.
    if element.name == "li" and len(links) == 1:
        link_text = links[0].get_text(" ", strip=True).strip()

        if link_text and len(link_text) / max(len(text), 1) > 0.7:
            return False

    # Reject containers dominated by linked text.
    if words and len(links) >= 2:
        linked_text = " ".join(
            link.get_text(" ", strip=True)
            for link in links
        )

        if len(linked_text) / max(len(text), 1) > 0.5:
            return False

    return True



def extract_clean_text(html: str, max_chars: int = 16000) -> str:
    """Extract readable paragraphs and headings while filtering boilerplate."""
    soup = BeautifulSoup(html, "html.parser")

    for selector in UNWANTED_SELECTORS:
        for element in soup.select(selector):
            element.decompose()

    content = (
        soup.find("article")
        or soup.find("main")
        or soup.body
        or soup
    )

    blocks = content.find_all(
        ["h1", "h2", "h3", "h4", "p", "li", "blockquote"],
    )

    extracted_blocks = []

    for block in blocks:
        if not is_useful_content_block(block):
            continue

        text = " ".join(block.get_text(" ", strip=True).split())

        if text and text not in extracted_blocks:
            extracted_blocks.append(text)

    # Fallback for pages without standard content elements.
    if not extracted_blocks:
        fallback = " ".join(content.get_text(" ", strip=True).split())
        return fallback[:max_chars]

    result = "\n".join(extracted_blocks)

    return result[:max_chars]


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
