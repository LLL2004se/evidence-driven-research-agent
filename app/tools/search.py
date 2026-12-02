import httpx
from app.config import settings

async def search_web(query: str, max_results: int = 8) -> list[dict]:
    """Search with Tavily. Returns no results if no key is configured."""
    if not settings.tavily_api_key:
        return []
    payload = {"api_key": settings.tavily_api_key, "query": query,
               "max_results": max_results, "search_depth": "basic"}
    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        response = await client.post("https://api.tavily.com/search", json=payload)
        response.raise_for_status()
        data = response.json()
    return [{"url": x.get("url", ""), "title": x.get("title", ""),
             "content": x.get("content", "")} for x in data.get("results", []) if x.get("url")]
