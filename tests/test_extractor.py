
from app.research.extractor import extract_evidence


def test_extract_evidence_returns_source_metadata():
    pages = [{
        "url": "https://example.com/rag",
        "title": "RAG Guide",
        "retrieved_at": "2026-12-02T10:00:00",
        "text": (
            "Retrieval augmented generation retrieves relevant documents "
            "before generating an answer. "
            "This process provides useful context to language models."
        ),
    }]

    evidence = extract_evidence(
        pages,
        "How does retrieval augmented generation work?",
    )

    assert len(evidence) == 1
    assert evidence[0]["url"] == pages[0]["url"]
    assert evidence[0]["title"] == pages[0]["title"]
    assert evidence[0]["id"].startswith("ev-")
    assert evidence[0]["excerpt"]


def test_extract_evidence_handles_empty_pages():
    assert extract_evidence([], "How does RAG work?") == []


def test_extract_evidence_skips_irrelevant_content():
    pages = [{
        "url": "https://example.com/page",
        "title": "Unrelated Page",
        "retrieved_at": "2026-12-02T10:00:00",
        "text": "The weather is sunny today and birds are flying outside.",
    }]

    evidence = extract_evidence(
        pages,
        "How does retrieval augmented generation work?",
    )

    assert evidence == []


def test_extract_evidence_removes_duplicate_sentences():
    sentence = (
        "Retrieval augmented generation retrieves relevant documents "
        "to provide useful context for language models."
    )

    pages = [{
        "url": "https://example.com/duplicate",
        "title": "Duplicate Test",
        "retrieved_at": "2026-12-02T10:00:00",
        "text": f"{sentence} {sentence}",
    }]

    evidence = extract_evidence(
        pages,
        "How does retrieval augmented generation work?",
    )

    assert len(evidence) == 1
    assert evidence[0]["excerpt"].count(sentence) == 1


def test_extract_evidence_prioritizes_relevant_sentences():
    pages = [{
        "url": "https://example.com/ranking",
        "title": "Ranking Test",
        "retrieved_at": "2026-12-02T10:00:00",
        "text": (
            "The weather is sunny and birds are flying outside today. "
            "Retrieval augmented generation retrieves relevant documents "
            "to provide useful context for language models."
        ),
    }]

    evidence = extract_evidence(
        pages,
        "How does retrieval augmented generation work?",
    )

    assert len(evidence) == 1
    assert "retrieval augmented generation" in evidence[0]["excerpt"].lower()


from app.research.extractor import is_boilerplate


def test_is_boilerplate_rejects_documentation_paths():
    sentence = (
        'DOC_PATHS = ["oss/python/langchain/agents", '
        '"oss/python/langchain/tools"]'
    )

    assert is_boilerplate(sentence)


def test_is_boilerplate_rejects_code_like_content():
    sentence = (
        "import langchain.tools and from langchain.agents "
        "import create_agent for application setup"
    )

    assert is_boilerplate(sentence)


def test_extract_evidence_keeps_useful_rag_explanation():
    pages = [
        {
            "url": "https://example.com/rag",
            "title": "RAG explanation",
            "retrieved_at": "2026-12-02T00:00:00+00:00",
            "text": (
                "DOC_PATHS = documentation navigation entries. "
                "Retrieval augmented generation grounds language model "
                "responses in relevant external documents. "
                "This retrieval process can reduce hallucinations by "
                "providing factual context during answer generation."
            ),
        }
    ]

    evidence = extract_evidence(
        pages,
        "How does retrieval augmented generation reduce hallucinations?",
    )

    assert len(evidence) == 1
    assert "grounds language model responses" in evidence[0]["excerpt"]
    assert "DOC_PATHS" not in evidence[0]["excerpt"]
