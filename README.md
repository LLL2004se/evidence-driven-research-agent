# Evidence-Driven Research Agent

An evidence-driven technical research agent built with FastAPI, Python, SQLite and an OpenAI-compatible LLM API.

## Features

- Bounded research planning (maximum four subquestions)
- Approved-domain URL allowlist
- Optional Tavily search integration
- HTTP fetching, HTML extraction and SQLite page caching
- Evidence records with URL, title, retrieval timestamp and stable ID
- LLM-based research synthesis
- Citation ID validation
- LLM-assisted claim verification against cited evidence
- Supported, partially supported, unsupported and unverifiable claim statuses
- Flagged summaries and findings requiring manual review
- Contradiction and limitation reporting
- Asynchronous FastAPI research job API
- JSON status endpoint and Markdown report export
- Execution trace and automated tests

## Important Scope and Limitations

This is a working portfolio project, not a production-ready research platform.

Without `TAVILY_API_KEY`, the agent uses supplied seed URLs or URLs included in the research request.

Without `LLM_API_KEY`, the agent can collect evidence but cannot perform LLM-based synthesis and claim verification.

Citation validation checks whether referenced evidence IDs exist. LLM-based claim verification evaluates whether claims are supported by their cited evidence, but it is not a guarantee of factual correctness. Human review and a labeled evaluation dataset are still necessary.

Webpage content is treated as untrusted input. The fetcher restricts requests to configured source domains and rechecks redirect destinations.

Do not expose this service publicly without additional SSRF protection, authentication, rate limiting, concurrency controls, file-size limits and network-egress restrictions.

## Setup (Windows CMD)

```cmd
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and configure your API keys if available. Never commit `.env` or expose API keys.

## Run

```cmd
uvicorn app.main:app --reload
```

Open: http://127.0.0.1:8000/docs

## Example Research Request

```json
{
  "question": "Compare Qdrant and Weaviate for metadata filtering in enterprise RAG applications.",
  "domain": "vector database documentation",
  "source_urls": [
    "https://qdrant.tech/documentation/",
    "https://docs.weaviate.io/"
  ]
}
```

Submit the request to:

`POST /research`

Check job status:

`GET /research/{job_id}`

Download the Markdown report:

`GET /research/{job_id}/report`

## Tests

```cmd
python -m pytest -v
```

## Future Engineering Milestones

1. Improve query-specific source discovery and domain approval.
2. Improve evidence-level claim verification and contradiction detection.
3. Build a labeled evaluation dataset and compare against a one-shot baseline.
4. Add retry budgets and checkpoint recovery.
5. Add structured logging, rate limits and deployment hardening.
6. Evaluate retrieval quality, citation precision and claim verification accuracy.