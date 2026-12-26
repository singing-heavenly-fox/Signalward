from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from services.content_service import ContentService  # noqa: E402
from services.you_contents import YouContentsClient  # noqa: E402


class EmptyContentsClient(YouContentsClient):
    """Contents client that returns an empty result array / blank markdown."""

    async def contents(self, url: str):  # noqa: ARG002
        return {"url": url, "title": "", "markdown": ""}


@pytest.mark.asyncio
async def test_contents_mock_returns_markdown():
    client = YouContentsClient(mock_mode=True)
    res = await client.contents("https://example.com/page")
    assert res["url"] == "https://example.com/page"
    assert isinstance(res["markdown"], str)
    assert len(res["markdown"]) > 0


@pytest.mark.asyncio
async def test_content_service_empty_markdown_handled_gracefully():
    svc = ContentService(contents_client=EmptyContentsClient(mock_mode=True))
    fetched = await svc.fetch("https://example.com/empty")
    assert fetched["markdown"] == ""
    assert fetched["hash"] != ""
