from pydantic import BaseModel, Field, HttpUrl
from typing import Literal

class ResearchRequest(BaseModel):
    question: str = Field(min_length=12, max_length=2000)
    domain: str = Field(default="technical research", max_length=120)
    source_urls: list[HttpUrl] = Field(default_factory=list, max_length=20)

class SubQuestion(BaseModel):
    id: str
    question: str

class Evidence(BaseModel):
    id: str
    url: str
    title: str
    retrieved_at: str
    excerpt: str
    source_domain: str

class ResearchReport(BaseModel):
    question: str
    summary: str
    findings: list[str]
    contradictions: list[str]
    unknowns: list[str]
    citations: list[Evidence]
    limitations: list[str]
    status: Literal["completed", "partial", "insufficient_evidence"]
