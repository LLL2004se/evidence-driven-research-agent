from app.agent.planner import plan_questions

def test_planner_is_bounded():
    questions = plan_questions("Compare three vector databases for RAG", "technical")
    assert 1 <= len(questions) <= 4
    assert all(isinstance(q, str) and q for q in questions)
