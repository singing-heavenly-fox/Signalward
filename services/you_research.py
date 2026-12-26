from __future__ import annotations

from typing import Any

from .you_base import YouBaseClient


class YouResearchClient(YouBaseClient):
    """Client for POST https://api.you.com/v1/research (lite + output_schema)."""

    def __init__(self, api_key: str | None = None, mock_mode: bool = False):
        super().__init__(
            api_key=api_key, base_url="https://api.you.com/v1", mock_mode=mock_mode
        )

    async def research(
        self,
        query: str,
        lite: bool = True,
        output_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"query": query, "lite": lite}
        if output_schema:
            payload["output_schema"] = output_schema
        if self.mock_mode:
            return {
                "query": query,
                "summary": f"Mock research summary for '{query}'",
                "findings": [
                    {
                        "claim": "Mock finding A: significant signal detected",
                        "severity": "high",
                        "sources": ["https://example.com/mock/a"],
                    },
                    {
                        "claim": "Mock finding B: routine observation",
                        "severity": "medium",
                        "sources": ["https://example.com/mock/b"],
                    },
                ],
            }
        return await self.post("research", payload)
