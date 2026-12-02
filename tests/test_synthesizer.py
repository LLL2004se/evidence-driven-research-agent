
import json

import pytest

from app.agent.synthesizer import validate_response
validate_response,
from app.agent.synthesizer import (
    synthesize,
    validate_synthesis_citations,
)
from app.config import settings


EVIDENCE = [
    {
        "id": "ev-123",
        "title": "RAG Documentation",
        "url": "https://example.com/rag",
        "excerpt": "RAG retrieves relevant external information before generating an answer.",
    }
]


def valid_response():
    return {
        "answer_status": "answered",
        "summary": "RAG retrieves external information before generation [ev-123].",
        "findings": [
            "RAG uses a retrieval step before generation [ev-123]."
        ],
        "contradictions": [],
        "unknowns": [],
        "limitations": [],
        "citation_ids": ["ev-123"],
    }


def test_valid_citations_are_accepted():
    issues = validate_synthesis_citations(
        valid_response(),
        EVIDENCE,
    )

    assert issues == []


def test_missing_inline_citation_is_rejected():
    result = valid_response()
    result["summary"] = "RAG retrieves external information."

    issues = validate_synthesis_citations(
        result,
        EVIDENCE,
    )

    assert any("Missing citation" in issue for issue in issues)


def test_unknown_inline_citation_is_rejected():
    result = valid_response()
    result["summary"] = "RAG retrieves information [ev-unknown]."

    issues = validate_synthesis_citations(
        result,
        EVIDENCE,
    )

    assert any("Unknown inline citation ID" in issue for issue in issues)


@pytest.mark.anyio
async def test_synthesizer_retries_after_invalid_citations(monkeypatch):
    from unittest.mock import AsyncMock

    responses = [
        valid_response(),
        valid_response(),
    ]

    responses[0]["summary"] = "RAG retrieves information."
    responses[0]["citation_ids"] = []

    class MockResponse:
        def __init__(self, result):
            self.result = result

        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(self.result)
                        }
                    }
                ]
            }

    mock_client = AsyncMock()
    mock_client.post.side_effect = [
        MockResponse(result)
        for result in responses
    ]

    class MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return mock_client

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(
        "app.agent.synthesizer.httpx.AsyncClient",
        MockAsyncClient,
    )
    monkeypatch.setattr(settings, "llm_api_key", "test-key")

    result = await synthesize(
        "How does RAG work?",
        EVIDENCE,
    )

    assert mock_client.post.await_count == 2
    assert result["citation_ids"] == ["ev-123"]
    assert "[ev-123]" in result["summary"]


@pytest.mark.anyio
async def test_synthesizer_fails_closed_after_two_invalid_responses(monkeypatch):
    from unittest.mock import AsyncMock

    invalid = valid_response()
    invalid["summary"] = "RAG retrieves information."
    invalid["citation_ids"] = []

    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(invalid)
                        }
                    }
                ]
            }

    mock_client = AsyncMock()
    mock_client.post.return_value = MockResponse()

    class MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return mock_client

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(
        "app.agent.synthesizer.httpx.AsyncClient",
        MockAsyncClient,
    )
    monkeypatch.setattr(settings, "llm_api_key", "test-key")

    result = await synthesize(
        "How does RAG work?",
        EVIDENCE,
    )

    assert mock_client.post.await_count == 2
    assert result["citation_ids"] == []
    assert result["findings"] == []
    assert "No citation-compliant synthesis" in result["summary"]

def test_missing_citation_in_unknowns_is_rejected():
    result = valid_response()
    result["unknowns"] = [
        "The exact retrieval latency is unknown."
    ]

    issues = validate_synthesis_citations(
        result,
        EVIDENCE,
    )

    assert any(
        "Missing citation in unknowns" in issue
        for issue in issues
    )


def test_missing_citation_in_limitations_is_rejected():
    result = valid_response()
    result["limitations"] = [
        "The evidence covers only one retrieval approach."
    ]

    issues = validate_synthesis_citations(
        result,
        EVIDENCE,
    )

    assert any(
        "Missing citation in limitations" in issue
        for issue in issues
    )

def test_valid_answer_status_is_accepted():
    validate_response(valid_response())


@pytest.mark.parametrize(
    "status",
    [
        "answered",
        "partially_answered",
        "insufficient_evidence",
    ],
)
def test_all_supported_answer_statuses_are_accepted(status):
    result = valid_response()
    result["answer_status"] = status

    validate_response(result)


def test_invalid_answer_status_is_rejected():
    result = valid_response()
    result["answer_status"] = "verified"

    with pytest.raises(ValueError, match="Invalid answer_status"):
        validate_response(result)


def test_missing_answer_status_is_rejected():
    result = valid_response()
    del result["answer_status"]

    with pytest.raises(ValueError, match="answer_status"):
        validate_response(result)