
import pytest
from fastapi.testclient import TestClient

import app.main as main


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "initialize", lambda: None)
    monkeypatch.setattr(main, "recover_interrupted_jobs", lambda: 0)

    with TestClient(main.app) as test_client:
        yield test_client


def test_start_research_creates_job(client, monkeypatch):
    created = {}

    def fake_create_job(job_id, question):
        created["job_id"] = job_id
        created["question"] = question

    async def fake_execute_job(job_id, payload):
        pass

    monkeypatch.setattr(main, "create_job", fake_create_job)
    monkeypatch.setattr(main, "execute_job", fake_execute_job)

    response = client.post(
        "/research",
        json={
            "question": "What is retrieval augmented generation?",
            "domain": "AI",
            "source_urls": [],
        },
    )

    assert response.status_code == 202
    assert response.json()["status"] == "queued"
    assert response.json()["job_id"] == created["job_id"]
    assert created["question"] == "What is retrieval augmented generation?"


def test_get_research_status(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "get_job",
        lambda job_id: {
            "id": job_id,
            "status": "completed",
            "question": "What is RAG?",
            "error": None,
            "report": {},
        },
    )

    response = client.get("/research/test-job-123")

    assert response.status_code == 200
    assert response.json()["status"] == "completed"


def test_failed_job_exposes_error(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "get_job",
        lambda job_id: {
            "id": job_id,
            "status": "failed",
            "question": "What is RAG?",
            "error": "RuntimeError: Research service unavailable",
            "report": None,
        },
    )

    response = client.get("/research/test-job-123")

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert "Research service unavailable" in response.json()["error"]


def test_report_not_ready_returns_conflict(client, monkeypatch):
    monkeypatch.setattr(
        main,
        "get_job",
        lambda job_id: {
            "id": job_id,
            "status": "running",
            "report": None,
        },
    )

    response = client.get("/research/test-job-123/report")

    assert response.status_code == 409


def test_unknown_job_returns_404(client, monkeypatch):
    monkeypatch.setattr(main, "get_job", lambda job_id: None)

    response = client.get("/research/unknown-job")

    assert response.status_code == 404


def test_execute_job_records_unexpected_failure(monkeypatch, caplog):
    saved = {}

    def fake_update_job(job_id, status, report=None, error=None):
        saved["job_id"] = job_id
        saved["status"] = status
        saved["error"] = error

    async def fake_run_research(question, domain, source_urls):
        raise RuntimeError("Simulated research failure")

    monkeypatch.setattr(main, "update_job", fake_update_job)
    monkeypatch.setattr(main, "run_research", fake_run_research)

    from app.schemas import ResearchRequest

    payload = ResearchRequest(
        question="What is retrieval augmented generation?",
        domain="AI",
        source_urls=[],
    )

    import asyncio

    asyncio.run(main.execute_job("test-job-456", payload))

    assert saved["job_id"] == "test-job-456"
    assert saved["status"] == "failed"
    assert "RuntimeError" in saved["error"]
    assert "Simulated research failure" in saved["error"]

    assert "Research job failed" in caplog.text
    assert "test-job-456" in caplog.text
    assert "Simulated research failure" in caplog.text

def test_execute_job_handles_initial_status_update_failure(monkeypatch):
    calls = []

    def fake_update_job(job_id, status, report=None, error=None):
        calls.append(status)

        if status == "running":
            raise RuntimeError("Database update failed")

    async def fake_run_research(question, domain, source_urls):
        raise AssertionError("Research should not start")

    monkeypatch.setattr(main, "update_job", fake_update_job)
    monkeypatch.setattr(main, "run_research", fake_run_research)

    from app.schemas import ResearchRequest
    import asyncio

    payload = ResearchRequest(
        question="What is retrieval augmented generation?",
        domain="AI",
        source_urls=[],
    )

    asyncio.run(main.execute_job("test-job-789", payload))

    assert calls == ["running", "failed"]
