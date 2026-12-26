from __future__ import annotations

from typing import Any

from .you_base import YouBaseClient


class YouContentsClient(YouBaseClient):
    """Client for POST https://ydc-index.io/v1/contents (clean Markdown)."""

    def __init__(self, api_key: str | None = None, mock_mode: bool = False):
        super().__init__(
            api_key=api_key, base_url="https://ydc-index.io/v1", mock_mode=mock_mode
        )

    async def contents(self, url: str) -> dict[str, Any]:
        payload = {"url": url}
        if self.mock_mode:
            return {
                "url": url,
                "title": f"Mock Page: {url}",
                "markdown": (
                    f"# Mock Page: {url}\n\n"
                    "This is mock page content fetched via the You.com Contents API.\n\n"
                    "## Section A\n\n"
                    "Some stable baseline content for change-detection testing.\n\n"
                    "## Section B\n\n"
                    "More stable content that should not change between polls.\n"
                ),
            }
        return await self.post("contents", payload)
