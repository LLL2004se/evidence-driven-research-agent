import asyncio
import pytest

import app.agent.runner as runner

from app.agent.runner import determine_verification_status


def test_verification_status_is_verified():
    evidence = [{"id": "ev-123"}]
    claims = [
        {"status": "supported"},
        {"status": "supported"},
    ]

    assert determine_verification_status(
        evidence, claims
    ) == "verified"


def test_verification_status_is_needs_review():
    evidence = [{"id": "ev-123"}]
    claims = [
        {"status": "supported"},
        {"status": "unsupported"},
    ]

    assert determine_verification_status(
        evidence, claims
    ) == "needs_review"


def test_verification_status_is_not_evaluated():
    evidence = [{"id": "ev-123"}]
    claims = []

    assert determine_verification_status(
        evidence, claims
    ) == "not_evaluated"


def test_verification_status_is_insufficient_evidence():
    evidence = []
    claims = []

    assert determine_verification_status(
        evidence, claims
    ) == "insufficient_evidence"


def test_empty_evidence_takes_priority():
    evidence = []
    claims = [{"status": "supported"}]

    assert determine_verification_status(
        evidence, claims
    ) == "insufficient_evidence"

def test_insufficient_answer_coverage_is_not_verified():
    evidence = [{"id": "ev-123"}]
    claims = [{"status": "supported"}]

    assert determine_verification_status(
        evidence,
        claims,
        "insufficient_evidence",
    ) == "insufficient_evidence"


def test_partial_answer_coverage_is_partially_verified():
    evidence = [{"id": "ev-123"}]
    claims = [{"status": "supported"}]

    assert determine_verification_status(
        evidence,
        claims,
        "partially_answered",
    ) == "partially_verified"


def test_answered_question_with_supported_claims_is_verified():
    evidence = [{"id": "ev-123"}]
    claims = [
        {"status": "supported"},
        {"status": "supported"},
    ]

    assert determine_verification_status(
        evidence,
        claims,
        "answered",
    ) == "verified"

def test_final_report_includes_answer_status(monkeypatch):
    async def fake_search_web(*args, **kwargs):
        return []

    async def fake_fetch_page(url, domains):
        return {
            "url": url,
            "title": "Test page",
            "content": "Test content",
        }

    async def fake_synthesize(question, evidence):
        return {
            "answer_status": "partially_answered",
            "summary": "A partial answer.",
            "findings": [],
            "contradictions": [],
            "unknowns": [],
            "limitations": [],
            "citation_ids": ["ev-123"],
        }

    async def fake_verify_claims(report, evidence):
        return [], []

    monkeypatch.setattr(
        runner, "plan_questions", lambda question, domain: []
    )
    monkeypatch.setattr(runner, "search_web", fake_search_web)
    monkeypatch.setattr(runner, "fetch_page", fake_fetch_page)
    monkeypatch.setattr(
        runner,
        "extract_evidence",
        lambda pages, question: [{"id": "ev-123"}],
    )
    monkeypatch.setattr(runner, "synthesize", fake_synthesize)
    monkeypatch.setattr(
        runner, "validate_synthesis_citations",
        lambda report, evidence: [],
    )
    monkeypatch.setattr(
        runner, "verify_citations",
        lambda report, evidence: (report, []),
    )
    monkeypatch.setattr(runner, "verify_claims", fake_verify_claims)
    monkeypatch.setattr(
        runner, "basic_claim_warnings", lambda text: []
    )
    monkeypatch.setattr(
        runner, "separate_findings", lambda claims: ([], [])
    )

    report, trace = asyncio.run(
        runner.run_research(
            "What is RAG?",
            "AI",
            ["https://example.com/docs"],
        )
    )

    assert report["answer_status"] == "partially_answered"

def test_search_failure_is_recorded_in_trace(monkeypatch):
    async def fake_search_web(*args, **kwargs):
        raise RuntimeError("Search service unavailable")

    async def fake_fetch_page(url, domains):
        return {
            "url": url,
            "title": "Test page",
            "content": "Test content",
        }

    async def fake_synthesize(question, evidence):
        return {
            "answer_status": "partially_answered",
            "summary": "A partial answer.",
            "findings": [],
            "contradictions": [],
            "unknowns": [],
            "limitations": [],
            "citation_ids": [],
        }

    monkeypatch.setattr(
        runner, "plan_questions",
        lambda question, domain: ["What is RAG?"]
    )
    monkeypatch.setattr(runner, "search_web", fake_search_web)
    monkeypatch.setattr(runner, "fetch_page", fake_fetch_page)
    monkeypatch.setattr(
        runner, "extract_evidence",
        lambda pages, question: [],
    )
    monkeypatch.setattr(runner, "synthesize", fake_synthesize)
    monkeypatch.setattr(
        runner, "validate_synthesis_citations",
        lambda report, evidence: [],
    )
    monkeypatch.setattr(
        runner, "verify_citations",
        lambda report, evidence: (report, []),
    )
    monkeypatch.setattr(
        runner, "verify_claims",
        lambda report, evidence: asyncio.sleep(0, result=([], [])),
    )
    monkeypatch.setattr(
        runner, "basic_claim_warnings", lambda text: []
    )
    monkeypatch.setattr(
        runner, "separate_findings", lambda claims: ([], [])
    )

    report, trace = asyncio.run(
        runner.run_research(
            "What is RAG?",
            "AI",
            ["https://example.com/docs"],
        )
    )

    search_errors = [
        item for item in trace
        if item.get("step") == "search"
    ]

    assert len(search_errors) == 1
    assert "RuntimeError" in str(search_errors[0])