
import pytest
from app.verification.verifier import separate_findings
from app.verification.verifier import (
    extract_citation_ids,
    verify_citations,
    verify_claims,
)
from app.config import settings


def test_extract_citation_ids():
    text = "Qdrant supports filtering [ev-123] and hybrid search [ev-456]."

    result = extract_citation_ids(text)

    assert result == ["ev-123", "ev-456"]


def test_extract_multiple_ids_from_one_citation():
    text = "Both sources support this [ev-123, ev-456]."

    result = extract_citation_ids(text)

    assert result == ["ev-123", "ev-456"]


def test_unknown_citations_are_removed():
    report = {
        "citation_ids": ["ev-123", "ev-invalid"]
    }

    evidence = [
        {"id": "ev-123"}
    ]

    updated_report, issues = verify_citations(report, evidence)

    assert updated_report["citation_ids"] == ["ev-123"]
    assert len(issues) == 1
    assert "ev-invalid" in issues[0]


@pytest.mark.anyio
async def test_claim_without_citation_is_unverifiable(monkeypatch):
    monkeypatch.setattr(settings, "llm_api_key", "")

    report = {
        "summary": "Qdrant is a vector database.",
        "findings": [],
    }

    claims, issues = await verify_claims(report, [])

    assert len(claims) == 1
    assert claims[0]["status"] == "unverifiable"
    assert "No valid evidence citation" in claims[0]["reason"]

from app.verification.verifier import separate_findings


def test_separate_supported_and_unsupported_findings():
    claims = [
        {
            "section": "finding",
            "claim": "Qdrant supports filtering.",
            "status": "supported",
            "reason": "Evidence supports this.",
        },
        {
            "section": "finding",
            "claim": "Qdrant guarantees 100% accuracy.",
            "status": "unsupported",
            "reason": "No evidence supports this.",
        },
    ]

    verified, flagged = separate_findings(claims)

    assert len(verified) == 1
    assert verified[0] == "Qdrant supports filtering."

    assert len(flagged) == 1
    assert flagged[0]["status"] == "unsupported"


def test_partially_supported_and_unverifiable_findings_are_flagged():
    claims = [
        {
            "section": "finding",
            "claim": "Claim A",
            "status": "partially_supported",
            "reason": "Only part is supported.",
        },
        {
            "section": "finding",
            "claim": "Claim B",
            "status": "unverifiable",
            "reason": "Insufficient evidence.",
        },
    ]

    verified, flagged = separate_findings(claims)

    assert verified == []
    assert len(flagged) == 2
    assert flagged[0]["status"] == "partially_supported"
    assert flagged[1]["status"] == "unverifiable"


def test_summary_claims_are_not_treated_as_findings():
    claims = [
        {
            "section": "summary",
            "claim": "Summary statement",
            "status": "supported",
            "reason": "Evidence supports this.",
        },
    ]

    verified, flagged = separate_findings(claims)

    assert verified == []
    assert flagged == []

def test_summary_flagging_logic():
    claims = [
        {
            "section": "summary",
            "claim": "Qdrant supports filtering.",
            "status": "unverifiable",
            "reason": "No valid evidence citation was attached.",
        }
    ]

    summary_verification = next(
        (
            claim
            for claim in claims
            if claim.get("section") == "summary"
        ),
        None,
    )

    flagged_summary = None

    if (
        summary_verification
        and summary_verification.get("status") != "supported"
    ):
        flagged_summary = {
            "claim": summary_verification.get("claim", ""),
            "status": summary_verification.get("status", "unverifiable"),
            "reason": summary_verification.get("reason", ""),
        }

    assert flagged_summary is not None
    assert flagged_summary["status"] == "unverifiable"
    assert flagged_summary["claim"] == "Qdrant supports filtering."

def test_inline_citations_are_added_to_citation_ids():
    report = {
        "summary": "Qdrant supports filtering [ev-123].",
        "findings": [
            "Weaviate supports cloud deployment [ev-456]."
        ],
        "contradictions": [],
        "citation_ids": ["ev-123"],
    }

    evidence = [
        {"id": "ev-123"},
        {"id": "ev-456"},
    ]

    updated_report, issues = verify_citations(
        report,
        evidence,
    )

    assert updated_report["citation_ids"] == [
        "ev-123",
        "ev-456",
    ]

    assert issues == []

def test_unknown_inline_citations_are_flagged():
    report = {
        "summary": "Qdrant supports filtering [ev-missing].",
        "findings": [],
        "contradictions": [],
        "citation_ids": [],
    }

    evidence = [
        {"id": "ev-123"},
    ]

    updated_report, issues = verify_citations(
        report,
        evidence,
    )

    assert updated_report["citation_ids"] == []

    assert any(
        "Unknown inline citation ID: ev-missing" in issue
        for issue in issues
    )

def test_duplicate_inline_citations_are_not_repeated():
    report = {
        "summary": "Qdrant supports filtering [ev-123].",
        "findings": [
            "Qdrant also supports filtering [ev-123]."
        ],
        "contradictions": [],
        "citation_ids": ["ev-123"],
    }

    evidence = [
        {"id": "ev-123"},
    ]

    updated_report, issues = verify_citations(
        report,
        evidence,
    )

    assert updated_report["citation_ids"] == ["ev-123"]
    assert issues == []

def test_malformed_citation_ids_do_not_crash():
    report = {
        "summary": "Qdrant supports filtering.",
        "findings": [],
        "contradictions": [],
        "citation_ids": [
            "ev-123",
            None,
            123,
            ["ev-456"],
        ],
    }

    evidence = [
        {"id": "ev-123"},
    ]

    updated_report, issues = verify_citations(
        report,
        evidence,
    )

    assert updated_report["citation_ids"] == ["ev-123"]
    assert len(issues) == 3

@pytest.mark.anyio
async def test_malformed_evidence_entries_do_not_crash():
    report = {
        "summary": "Qdrant supports filtering [ev-123].",
        "findings": [],
        "contradictions": [],
        "citation_ids": ["ev-123"],
    }

    evidence = [
        {"id": "ev-123", "excerpt": "Filtering is supported."},
        {},
        {"excerpt": "Missing ID"},
        {"id": None},
        {"id": 123},
        None,
    ]

    claims, issues = await verify_claims(report, evidence)

    assert len(claims) == 1
    assert claims[0]["status"] == "unverifiable" or claims[0]["status"] in {
        "supported",
        "partially_supported",
        "unsupported",
    }

@pytest.mark.anyio
@pytest.mark.parametrize(
    "mock_results, expected_status, expected_issue",
    [
        (
            [{"claim_index": "0", "status": "supported"}],
            "unverifiable",
            "Invalid claim index",
        ),
        (
            [{"claim_index": 99, "status": "supported"}],
            "unverifiable",
            "Unexpected claim index",
        ),
        (
            [{"claim_index": 0, "status": "invalid_status"}],
            "unverifiable",
            "Invalid verification status",
        ),
        (
            [
                {"claim_index": 0, "status": "supported"},
                {"claim_index": 0, "status": "unsupported"},
            ],
            "unverifiable",
            "Duplicate verification result",
        ),
    ],
)
async def test_malformed_llm_verifier_responses(
    monkeypatch,
    mock_results,
    expected_status,
    expected_issue,
):
    import json
    from unittest.mock import AsyncMock, Mock

    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": json.dumps({
                                "results": mock_results
                            })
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
        "app.verification.verifier.httpx.AsyncClient",
        MockAsyncClient,
    )

    monkeypatch.setattr(settings, "llm_api_key", "test-key")

    report = {
        "summary": "Qdrant supports filtering [ev-123].",
        "findings": [],
    }

    evidence = [
        {
            "id": "ev-123",
            "title": "Qdrant documentation",
            "url": "https://qdrant.tech",
            "excerpt": "Qdrant supports filtering.",
        }
    ]

    claims, issues = await verify_claims(report, evidence)

    assert len(claims) == 1
    assert claims[0]["status"] == expected_status
    assert any(expected_issue in issue for issue in issues)

def test_inline_citations_in_all_factual_sections():
    report = {
        "summary": "Summary [ev-1].",
        "findings": ["Finding [ev-2]."],
        "contradictions": ["Contradiction [ev-3]."],
        "unknowns": ["Unknown [ev-4]."],
        "limitations": ["Limitation [ev-5]."],
        "citation_ids": [],
    }

    evidence = [
        {"id": "ev-1"},
        {"id": "ev-2"},
        {"id": "ev-3"},
        {"id": "ev-4"},
        {"id": "ev-5"},
    ]

    updated_report, issues = verify_citations(report, evidence)

    assert updated_report["citation_ids"] == [
        "ev-1",
        "ev-2",
        "ev-3",
        "ev-4",
        "ev-5",
    ]
    assert issues == []


@pytest.mark.anyio
async def test_verify_claims_includes_all_factual_sections(monkeypatch):
    monkeypatch.setattr(settings, "llm_api_key", "")

    report = {
        "summary": "Summary claim.",
        "findings": ["Finding claim."],
        "contradictions": ["Contradiction claim."],
        "unknowns": ["Unknown claim."],
        "limitations": ["Limitation claim."],
    }

    claims, issues = await verify_claims(report, [])

    assert [claim["section"] for claim in claims] == [
        "summary",
        "finding",
        "contradiction",
        "unknown",
        "limitation",
    ]

    assert len(claims) == 5

    assert all(
        claim["status"] == "unverifiable"
        for claim in claims
    )

@pytest.mark.anyio
async def test_verifier_reports_http_api_errors(monkeypatch):
    import httpx
    from unittest.mock import AsyncMock

    class MockResponse:
        status_code = 429
        text = '{"error": {"message": "Rate limit exceeded"}}'

        def raise_for_status(self):
            request = httpx.Request(
                "POST",
                "https://api.example.com/chat/completions",
            )

            response = httpx.Response(
                self.status_code,
                text=self.text,
                request=request,
            )

            raise httpx.HTTPStatusError(
                "Rate limit exceeded",
                request=request,
                response=response,
            )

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
        "app.verification.verifier.httpx.AsyncClient",
        MockAsyncClient,
    )

    monkeypatch.setattr(settings, "llm_api_key", "test-key")

    report = {
        "summary": "Qdrant supports filtering [ev-123].",
        "findings": [],
    }

    evidence = [
        {
            "id": "ev-123",
            "title": "Qdrant documentation",
            "url": "https://qdrant.tech",
            "excerpt": "Qdrant supports filtering.",
        }
    ]

    claims, issues = await verify_claims(report, evidence)

    assert len(claims) == 1
    assert claims[0]["status"] == "unverifiable"

    assert any(
        "429" in issue and "Rate limit exceeded" in issue
        for issue in issues
    )