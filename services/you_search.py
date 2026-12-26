from __future__ import annotations

from typing import Any

from .you_base import YouBaseClient


class YouSearchClient(YouBaseClient):
    """Client for POST https://ydc-index.io/v1/search (freshness + highlights)."""

    def __init__(self, api_key: str | None = None, mock_mode: bool = False):
        super().__init__(
            api_key=api_key, base_url="https://ydc-index.io/v1", mock_mode=mock_mode
        )

    async def search(
        self,
        query: str,
        freshness: str | None = None,
        limit: int = 10,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"query": query, "limit": limit}
        if freshness:
            payload["freshness"] = freshness
        if self.mock_mode:
            return {
                "query": query,
                "results": [
                    {
                        "title": f"Mock result {i + 1} for '{query}'",
                        "url": f"https://example.com/mock/{i + 1}",
                        "score": round(0.95 - i * 0.05, 2),
                        "content": f"Mock search result content {i + 1} related to {query}.",
                        "highlights": [query],
                    }
                    for i in range(min(limit, 3))
                ],
            }
        return await self.post("search", payload)
