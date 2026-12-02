import json
import sqlite3
import psycopg
from psycopg.rows import dict_row
from pathlib import Path
from datetime import datetime, timezone
from app.config import settings

def connect():
    if settings.database_url:
        return psycopg.connect(
            settings.database_url,
            row_factory=dict_row,
        )

    Path(settings.database_path).parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    conn = sqlite3.connect(settings.database_path)
    conn.row_factory = sqlite3.Row
    return conn

def execute(db, query: str, params=()):
    if settings.database_url:
        query = query.replace("?", "%s")

    return db.execute(query, params)

def initialize():
    with connect() as db:
        execute(db, """
        CREATE TABLE IF NOT EXISTS jobs (
            id TEXT PRIMARY KEY, status TEXT NOT NULL,
            question TEXT NOT NULL, created_at TEXT NOT NULL,
            report_json TEXT, error TEXT
        )""")

        execute(db, """
        CREATE TABLE IF NOT EXISTS page_cache (
            url TEXT PRIMARY KEY, title TEXT NOT NULL,
            text TEXT NOT NULL, fetched_at TEXT NOT NULL
        )""")


def create_job(job_id: str, question: str):
    with connect() as db:
        execute(
            db,
            "INSERT INTO jobs(id,status,question,created_at) VALUES(?,?,?,?)",
            (
                job_id,
                "queued",
                question,
                datetime.now(timezone.utc).isoformat(),
            ),
        )

def update_job(job_id: str, status: str, report=None, error=None):
    with connect() as db:
        execute(
            db,
            "UPDATE jobs SET status=?, report_json=?, error=? WHERE id=?",
            (
                status,
                json.dumps(report, ensure_ascii=False) if report else None,
                error,
                job_id,
            ),
        )

def get_job(job_id: str):
    with connect() as db:
        row = execute(
            db,
            "SELECT * FROM jobs WHERE id=?",
            (job_id,),
        ).fetchone()

    if not row:
        return None

    result = dict(row)
    result["report"] = (
        json.loads(result["report_json"])
        if result["report_json"]
        else None
    )
    result.pop("report_json", None)

    return result

def get_cached_page(url: str):
    with connect() as db:
        row = execute(
            db,
            "SELECT * FROM page_cache WHERE url=?",
            (url,),
        ).fetchone()

    return dict(row) if row else None

def cache_page(url: str, title: str, text: str):
    fetched_at = datetime.now(timezone.utc).isoformat()

    with connect() as db:
        if settings.database_url:
            db.execute(
                """
                INSERT INTO page_cache(url, title, text, fetched_at)
                VALUES(%s, %s, %s, %s)
                ON CONFLICT(url) DO UPDATE SET
                    title = EXCLUDED.title,
                    text = EXCLUDED.text,
                    fetched_at = EXCLUDED.fetched_at
                """,
                (url, title, text, fetched_at),
            )
        else:
            db.execute(
                "INSERT OR REPLACE INTO page_cache VALUES(?,?,?,?)",
                (url, title, text, fetched_at),
            )

def recover_interrupted_jobs():
    with connect() as db:
        cursor = execute(
            db,
            """
            UPDATE jobs
            SET status = 'failed',
                error = 'Application restarted before research job completed.',
                report_json = NULL
            WHERE status IN ('queued', 'running')
            """,
        )

    return cursor.rowcount