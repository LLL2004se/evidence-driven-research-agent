
import pytest

from app.database import storage


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    database_file = tmp_path / "test_research.db"

    monkeypatch.setattr(
        storage.settings,
        "database_path",
        str(database_file),
    )

    storage.initialize()
    return database_file


def test_initialize_creates_database(test_db):
    assert test_db.exists()


def test_create_job_stores_queued_job(test_db):
    storage.create_job("job-001", "What is RAG?")

    job = storage.get_job("job-001")

    assert job is not None
    assert job["id"] == "job-001"
    assert job["status"] == "queued"
    assert job["question"] == "What is RAG?"
    assert job["report"] is None
    assert job["error"] is None
    assert job["created_at"] is not None


def test_update_job_stores_report(test_db):
    storage.create_job("job-002", "Explain machine learning")

    report = {
        "status": "completed",
        "summary": "Machine learning uses data to learn patterns.",
    }

    storage.update_job(
        "job-002",
        "completed",
        report=report,
    )

    job = storage.get_job("job-002")

    assert job["status"] == "completed"
    assert job["report"] == report
    assert job["error"] is None


def test_update_job_stores_failure_error(test_db):
    storage.create_job("job-003", "Explain neural networks")

    storage.update_job(
        "job-003",
        "failed",
        error="RuntimeError: Research failed",
    )

    job = storage.get_job("job-003")

    assert job["status"] == "failed"
    assert job["error"] == "RuntimeError: Research failed"
    assert job["report"] is None


def test_get_job_returns_none_for_unknown_job(test_db):
    assert storage.get_job("unknown-job") is None


def test_cache_page_stores_and_retrieves_page(test_db):
    url = "https://example.com/article"

    storage.cache_page(
        url,
        "Example Article",
        "This is example article content.",
    )

    page = storage.get_cached_page(url)

    assert page is not None
    assert page["url"] == url
    assert page["title"] == "Example Article"
    assert page["text"] == "This is example article content."
    assert page["fetched_at"] is not None


def test_cache_page_replaces_existing_page(test_db):
    url = "https://example.com/article"

    storage.cache_page(url, "Old Title", "Old content")
    storage.cache_page(url, "New Title", "New content")

    page = storage.get_cached_page(url)

    assert page["title"] == "New Title"
    assert page["text"] == "New content"

def test_recover_interrupted_jobs(test_db):
    storage.create_job("job-004", "Running research")
    storage.create_job("job-005", "Queued research")
    storage.create_job("job-006", "Completed research")

    storage.update_job("job-004", "running")
    storage.update_job("job-006", "completed", report={"summary": "Done"})

    storage.recover_interrupted_jobs()

    running_job = storage.get_job("job-004")
    queued_job = storage.get_job("job-005")
    completed_job = storage.get_job("job-006")

    assert running_job["status"] == "failed"
    assert "restart" in running_job["error"].lower()

    assert queued_job["status"] == "failed"
    assert "restart" in queued_job["error"].lower()

    assert completed_job["status"] == "completed"
    assert completed_job["report"] == {"summary": "Done"}


