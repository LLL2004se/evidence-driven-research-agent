from app.config import settings

def plan_questions(question: str, domain: str) -> list[str]:
    """Small deterministic planner; deliberately bounded to four subquestions.

    Replace/extend with an LLM planner later, while keeping the same output contract.
    """
    q = question.strip().rstrip("?")
    candidates = [
        f"What are the core concepts and capabilities relevant to: {q}?",
        f"What performance, scalability, and operational trade-offs matter for: {q}?",
        f"What security, reliability, and integration considerations apply to: {q}?",
        f"What limitations, costs, and evidence gaps should be considered for: {q}?"
    ]
    return candidates[:settings.max_subquestions]
