import pytest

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