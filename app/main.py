import logging
from contextlib import asynccontextmanager
from uuid import uuid4
from pathlib import Path
from fastapi.responses import FileResponse

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import PlainTextResponse

from app.config import settings
from app.schemas import ResearchRequest
from app.database.storage import (
    initialize,
    create_job,
    update_job,
    get_job,
    recover_interrupted_jobs,
)
from app.agent.runner import run_research


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()

    recovered_jobs = recover_interrupted_jobs()

    if recovered_jobs:
        logger.warning(
            "Recovered interrupted research jobs | count=%s",
            recovered_jobs,
        )

    yield

app = FastAPI(title="Evidence-Driven Research Agent", version="1.0.0", lifespan=lifespan)

@app.get("/", include_in_schema=False)
def homepage():
    return FileResponse(
        Path(__file__).parent / "static" / "index.html"
    )


async def execute_job(job_id: str, payload: ResearchRequest):
    logger.info("Research job started | job_id=%s", job_id)

    try:
        update_job(job_id, "running")

        report, trace = await run_research(
            payload.question,
            payload.domain,
            [str(u) for u in payload.source_urls],
        )

        report["execution_trace"] = trace

        update_job(
            job_id,
            report["status"],
            report=report,
        )

        logger.info(
            "Research job finished | job_id=%s | status=%s",
            job_id,
            report["status"],
        )

    except Exception as exc:
        logger.exception(
            "Research job failed | job_id=%s",
            job_id,
        )

        try:
            update_job(
                job_id,
                "failed",
                error=f"{type(exc).__name__}: {str(exc)[:500]}",
            )
        except Exception:
            logger.exception(
                "Failed to save research job failure | job_id=%s",
                job_id,
            )


@app.get("/health")
def health():
    return {"status": "ok", "service": "evidence-driven-research-agent"}

@app.post("/research", status_code=202)
async def start_research(payload: ResearchRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid4())
    create_job(job_id, payload.question)
    background_tasks.add_task(execute_job, job_id, payload)
    return {"job_id": job_id, "status": "queued", "status_url": f"/research/{job_id}"}

@app.get("/research/{job_id}")
def research_status(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Research job not found")
    return job

@app.get("/research/{job_id}/report", response_class=PlainTextResponse)
def download_report(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Research job not found")
    if not job.get("report"):
        raise HTTPException(status_code=409, detail="Report is not ready")
    r = job["report"]
    lines = [f"# {r['question']}", "", "## Summary", r["summary"], "", "## Findings"]
    lines += [f"- {x}" for x in r["findings"]]
    flagged_summary = r.get("flagged_summary")

    if flagged_summary:
        lines += ["", "## Flagged Summary"]
        lines.append(
            f"- **{flagged_summary.get('status', 'unverifiable').upper()}** "
            f"{flagged_summary.get('claim', '')}"
        )
        lines.append(
            f"  - Reason: {flagged_summary.get('reason', '')}"
        )

    flagged_findings = r.get("flagged_findings", [])

    if flagged_findings:
        lines += ["", "## Flagged Findings"]

        for item in flagged_findings:
            lines.append(
                f"- **{item.get('status', 'unverifiable').upper()}** "
                f"{item.get('claim', '')}"
            )
            lines.append(
                f"  - Reason: {item.get('reason', '')}"
            )
    lines += ["", "## Contradictions"] + [f"- {x}" for x in r["contradictions"]]
    lines += ["", "## Unknowns"] + [f"- {x}" for x in r["unknowns"]]
    lines += ["", "## Limitations"] + [f"- {x}" for x in r["limitations"]]

    lines += ["", "## Claim Verification"]

    for item in r.get("claim_verifications", []):
        lines.append(
            f"- **{item['status'].upper()}** "
            f"({item['section']}): {item['claim']}"
        )
        lines.append(f"  - Reason: {item['reason']}")

    lines += ["", "## Verification Issues"]
    lines += [
        f"- {x}"
        for x in r.get("verification_issues", [])
    ]

    lines += ["", "## Sources"]
    lines += [f"- [{x['title']}]({x['url']}) — {x['id']} (retrieved {x['retrieved_at']})" for x in r["citations"]]
    return "\n".join(lines)
