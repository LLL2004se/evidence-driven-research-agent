import hashlib
from urllib.parse import urlparse

def extract_evidence(pages: list[dict], question: str) -> list[dict]:
    """Create traceable excerpts from fetched pages.

    This baseline uses relevant sentence selection rather than claiming semantic
    extraction. The LLM synthesis step receives these excerpts as untrusted evidence.
    """
    terms = {w.lower().strip(".,:;!?()[]{}") for w in question.split() if len(w) > 3}
    evidence = []
    for page in pages:
        sentences = [s.strip() for s in page["text"].replace("!", ".").replace("?", ".").split(".") if len(s.strip()) > 35]
        ranked = sorted(sentences, key=lambda s: sum(t in s.lower() for t in terms), reverse=True)
        excerpt = ". ".join(ranked[:4])[:1800]
        if not excerpt:
            excerpt = page["text"][:1000]
        digest = hashlib.sha1(page["url"].encode()).hexdigest()[:10]
        evidence.append({
            "id": f"ev-{digest}", "url": page["url"], "title": page["title"],
            "retrieved_at": page["retrieved_at"], "excerpt": excerpt,
            "source_domain": urlparse(page["url"]).hostname or ""
        })
    return evidence
