from dataclasses import dataclass, field

@dataclass
class ResearchState:
    question: str
    domain: str
    source_urls: list[str]
    subquestions: list[str] = field(default_factory=list)
    pages: list[dict] = field(default_factory=list)
    evidence: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    trace: list[dict] = field(default_factory=list)
