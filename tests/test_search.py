import httpx
import pytest

from app.config import settings
from app.tools.search import search_web


@pytest.mark.anyio
async def test_search_returns_empty_without_api_key(monkeypatch):
    monkeypatch.setattr(settings, "tavily_api_key", "")

    results = await search_web("What is RAG?")

    assert results == []


@pytest.mark.anyio
async def test_search_returns_formatted_results(monkeypatch):
    from unittest.mock import AsyncMock

    monkeypatch.setattr(settings, "tavily_api_key", "test-key")

    from unittest.mock import AsyncMock, Mock

    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "results": [
            {
                "url": "https://example.com/rag",
                "title": "RAG Guide",
                "content": "Explanation of RAG.",
            }
        ]
    }
    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response

    class MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return mock_client

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(
        "app.tools.search.httpx.AsyncClient",
        MockAsyncClient,
    )

    results = await search_web("What is RAG?")

    assert len(results) == 1
    assert results[0]["url"] == "https://example.com/rag"
    assert results[0]["title"] == "RAG Guide"
    assert results[0]["content"] == "Explanation of RAG."


@pytest.mark.anyio
async def test_search_ignores_results_without_urls(monkeypatch):
    from unittest.mock import AsyncMock

    monkeypatch.setattr(settings, "tavily_api_key", "test-key")

    from unittest.mock import AsyncMock, Mock

    mock_response = Mock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "results": [
            {
                "title": "Missing URL",
                "content": "This result has no URL.",
            }
        ]
    }
    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response

    class MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return mock_client

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(
        "app.tools.search.httpx.AsyncClient",
        MockAsyncClient,
    )

    results = await search_web("What is RAG?")

    assert results == []

@pytest.mark.anyio
async def test_search_raises_on_http_error(monkeypatch):
    from unittest.mock import AsyncMock, Mock

    monkeypatch.setattr(settings, "tavily_api_key", "test-key")

    mock_response = Mock()
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Tavily API error",
        request=httpx.Request("POST", "https://api.tavily.com/search"),
        response=httpx.Response(
            429,
            request=httpx.Request(
                "POST",
                "https://api.tavily.com/search",
            ),
        ),
    )

    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response

    class MockAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return mock_client

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(
        "app.tools.search.httpx.AsyncClient",
        MockAsyncClient,
    )

    with pytest.raises(httpx.HTTPStatusError):
        await search_web("What is RAG?")