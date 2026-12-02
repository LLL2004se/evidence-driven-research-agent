import hashlib
import re
from urllib.parse import urlparse
import hashlib
import re
from urllib.parse import urlparse


STOP_WORDS = {
    "about", "after", "again", "also", "and", "are", "because",
    "before", "being", "between", "but", "can", "could", "does",
    "doing", "for", "from", "had", "has", "have", "how", "into",
    "its", "may", "might", "more", "most", "not", "our", "should",
    "that", "the", "their", "them", "then", "there", "these",
    "they", "this", "those", "through", "under", "using", "was",
    "were", "what", "when", "where", "which", "while", "who",
    "why", "will", "with", "would", "your",
}


def tokenize(text: str) -> set[str]:
    """Normalize text and return meaningful word tokens."""
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())

    return {
        word
        for word in words
        if len(word) > 2 and word not in STOP_WORDS
    }


def split_sentences(text: str) -> list[str]:
    """Split page text into readable sentences."""
    sentences = re.split(r"(?<=[.!?])\s+", text)

    return [
        sentence.strip()
        for sentence in sentences
        if len(sentence.strip()) > 35
    ]


def score_sentence(sentence: str, question_terms: set[str]) -> int:
    """Score a sentence using lexical term overlap."""
    sentence_terms = tokenize(sentence)

    if not sentence_terms or not question_terms:
        return 0

    overlap = sentence_terms & question_terms

    return len(overlap)


def extract_evidence(
    pages: list[dict],
    question: str,
) -> list[dict]:
    """Extract relevant, traceable excerpts from fetched pages.

    Uses deterministic lexical relevance scoring.
    This is not semantic similarity or factual verification.
    """
    question_terms = tokenize(question)
    evidence = []

    for page in pages:
        page_text = page.get("text", "")

        if not isinstance(page_text, str) or not page_text.strip():
            continue

        sentences = split_sentences(page_text)

        ranked = []
        seen_sentences = set()

        for index, sentence in enumerate(sentences):
            normalized = sentence.lower()

            if normalized in seen_sentences:
                continue

            seen_sentences.add(normalized)

            score = score_sentence(sentence, question_terms)

            if score > 0:
                ranked.append((score, index, sentence))

        ranked.sort(
            key=lambda item: (-item[0], item[1])
        )

        selected = [
            sentence
            for _, _, sentence in ranked[:4]
        ]

        excerpt = ". ".join(selected)[:1800]

        if not excerpt:
            continue

        url = page.get("url", "")
        digest = hashlib.sha1(url.encode()).hexdigest()[:10]

        evidence.append({
            "id": f"ev-{digest}",
            "url": url,
            "title": page.get("title", ""),
            "retrieved_at": page.get("retrieved_at", ""),
            "excerpt": excerpt,
            "source_domain": urlparse(url).hostname or "",
        })

    return evidence
