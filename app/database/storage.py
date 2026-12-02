import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from app.config import settings

def connect():
    Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    return conn

def initialize():
    with connect() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, status TEXT NOT NULL,
            question TEXT NOT NULL, created_at TEXT NOT NULL,
            report_json TEXT, error TEXT
        )""")
        db.execute("""
        CREATE TABLE IF NOT EXISTS page_cache (
            url TEXT PRIMARY KEY, title TEXT NOT NULL,
            text TEXT NOT NULL, fetched_at TEXT NOT NULL
        )""")

def create_job(job_id: str, question: str):
    with connect() as db:
        db.execute("INSERT INTO jobs(id,status,question,created_at) VALUES(?,?,?,?)",
                   (job_id, "queued", question, datetime.now(timezone.utc).isoformat()))

def update_job(job_id: str, status: str, report=None, error=None):
    with connect() as db:
        db.execute("UPDATE jobs SET status=?, report_json=?, error=? WHERE id=?",
                   (status, json.dumps(report, ensure_ascii=False) if report else None, error, job_id))

def get_job(job_id: str):
    with connect() as db:
        row = db.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not row:
        return None
    result = dict(row)
    result["report"] = json.loads(result["report_json"]) if result["report_json"] else None
    result.pop("report_json", None)
    return result

def get_cached_page(url: str):
    with connect() as db:
        row = db.execute("SELECT * FROM page_cache WHERE url=?", (url,)).fetchone()
    return dict(row) if row else None

def cache_page(url: str, title: str, text: str):
    with connect() as db:
        db.execute("INSERT OR REPLACE INTO page_cache VALUES(?,?,?,?)",
                   (url, title, text, datetime.now(timezone.utc).isoformat()))

def recover_interrupted_jobs():
    with connect() as db:
        cursor = db.execute(
            """
            UPDATE jobs
            SET status = 'failed',
                error = 'Application restarted before research job completed.',
                report_json = NULL
            WHERE status IN ('queued', 'running')
            """
        )

    return cursor.rowcount