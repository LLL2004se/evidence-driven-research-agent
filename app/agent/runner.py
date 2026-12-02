
from urllib.parse import urlparse

from app.agent.state import ResearchState
from app.agent.planner import plan_questions
from app.tools.search import search_web
from app.tools.fetch import fetch_page
from app.research.extractor import extract_evidence
from app.agent.synthesizer import (
    synthesize,
    validate_synthesis_citations,
)
from app.verification.verifier import (
    verify_citations,
    basic_claim_warnings,
    verify_claims,
    separate_findings,
)
from app.config import settings



DEFAULT_SOURCES = [
    "https://qdrant.tech/documentation/",
    "https://docs.pinecone.io/",
    "https://docs.weaviate.io/",
    "https://python.langchain.com/docs/",
    "https://fastapi.tiangolo.com/",
]


def determine_verification_status(
    evidence: list[dict],
    claim_verifications: list[dict],
    answer_status: str = "answered",
) -> str:
    if not evidence:
        return "insufficient_evidence"

    if answer_status == "insufficient_evidence":
        return "insufficient_evidence"

    if answer_status == "partially_answered":
        return "partially_verified"

    if not claim_verifications:
        return "not_evaluated"

    statuses = {
        claim.get("status")
        for claim in claim_verifications
    }

    if statuses == {"supported"}:
        return "verified"

    if statuses & {"unsupported", "unverifiable"}:
        return "needs_review"

    return "partially_verified"


async def run_research(
    question: str,
    domain: str,
    source_urls: list[str]
) -> tuple[dict, list[dict]]:

    urls = source_urls or DEFAULT_SOURCES

    domains = {
        urlparse(u).hostname.lower()
        for u in urls
        if urlparse(u).hostname
    }

    state = ResearchState(
        question=question,
        domain=domain,
        source_urls=urls,
    )

    state.subquestions = plan_questions(question, domain)

    state.trace.append({
        "step": "plan",
        "subquestion_count": len(state.subquestions),
    })

    candidates = [
        {"url": u, "title": "", "content": ""}
        for u in urls
    ]

    # Search each bounded subquestion if Tavily is configured.
    for subq in state.subquestions:
        try:
            candidates.extend(
                await search_web(subq, max_results=4)
            )
        except Exception as exc:
            state.errors.append(
                f"Search failed: {type(exc).__name__}"
            )

    unique = []
    seen = set()

    for item in candidates:
        url = item.get("url", "")
        host = urlparse(url).hostname

        if (
            url
            and host
            and any(
                host == d or host.endswith("." + d)
                for d in domains
            )
            and url not in seen
        ):
            unique.append(url)
            seen.add(url)

    state.trace.append({
        "step": "candidate_sources",
        "count": len(unique),
    })

    for url in unique[:settings.max_pages]:
        page = await fetch_page(url, domains)

        if page:
            state.pages.append(page)

    state.trace.append({
        "step": "fetch",
        "pages_fetched": len(state.pages),
    })

    # Extract traceable evidence.
    state.evidence = extract_evidence(
        state.pages,
        question,
    )

    # Generate the research report.
    raw_report = await synthesize(
        question,
        state.evidence,
    )

    synthesis_citation_issues = validate_synthesis_citations(
    raw_report,
    state.evidence,
)

    # Validate citation IDs.
    raw_report, citation_issues = verify_citations(
        raw_report,
        state.evidence,
    )

    # Perform claim-level verification.
    claim_verifications, claim_issues = await verify_claims(
        raw_report,
        state.evidence,
    )

    all_text = " ".join(
        [raw_report.get("summary", "")]
        + raw_report.get("findings", [])
    )

    warnings = basic_claim_warnings(all_text)

    # Include only evidence referenced by the report.
    citations = [
        e for e in state.evidence
        if e["id"] in raw_report.get("citation_ids", [])
    ]

        # Separate supported findings from claims needing manual review.
    verified_findings, flagged_findings = separate_findings(
        claim_verifications
    )

    # Identify whether the summary itself passed verification.
    summary_verification = next(
        (
            claim
            for claim in claim_verifications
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

    verification_status = determine_verification_status(
        state.evidence,
        claim_verifications,
        raw_report.get("answer_status", "insufficient_evidence"),
    )
        
    # Build final report.
    report = {
        "question": question,
        "answer_status": raw_report.get(
        "answer_status",
        "insufficient_evidence",),
        "summary": raw_report.get("summary", ""),
        "flagged_summary": flagged_summary,
        "findings": verified_findings,
        "flagged_findings": flagged_findings,
        "contradictions": raw_report.get("contradictions", []),
        "unknowns": raw_report.get("unknowns", []),
        "limitations": raw_report.get("limitations", []),
        "claim_verifications": claim_verifications,
        "verification_issues": (
    citation_issues
    + claim_issues
    + synthesis_citation_issues
    + warnings
),
        "citations": citations,
        "verification_status": verification_status,
        "status": (
            "completed"
            if state.pages and settings.llm_api_key
            else "partial"
            if state.pages
            else "insufficient_evidence"
        ),
    }


    # Record verification statistics in the execution trace.
    verification_counts = {
        status: sum(
            1 for claim in claim_verifications
            if claim["status"] == status
        )
        for status in [
            "supported",
            "partially_supported",
            "unsupported",
            "unverifiable",
        ]
    }

    trace = state.trace + [
        {
            "step": "search",
            "errors": state.errors,
        },
        {
            "step": "citation_validation",
            "issues": citation_issues,
        },
        {
            "step": "claim_verification",
            "total_claims": len(claim_verifications),
            "results": verification_counts,
            "issues": claim_issues,
        },
        {
    "step": "verification",
    "issues": (
        citation_issues
        + claim_issues
        + synthesis_citation_issues
        + warnings
    ),
},
    ]

    return report, trace
