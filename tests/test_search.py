from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from services.you_search import YouSearchClient  # noqa: E402
from utils.url_utils import canonicalize_url  # noqa: E402


def test_canonicalize_url_strips_utm_and_fragment():
    assert canonicalize_url("https://Example.COM/Page/?utm_source=newsletter&id=1#section") == (
        "https://example.com/Page?id=1"
    )


def test_canonicalize_url_trailing_slash():
    assert canonicalize_url("https://example.com/page/") == "https://example.com/page"
    assert canonicalize_url("https://example.com/") == "https://example.com/"


def test_canonicalize_url_defaults_to_https():
    assert canonicalize_url("example.com/page") == "https://example.com/page"


def test_canonicalize_url_preserves_path_case():
    assert canonicalize_url("https://example.com/Case/Path") == "https://example.com/Case/Path"


@pytest.mark.asyncio
async def test_search_mock_returns_results():
    client = YouSearchClient(mock_mode=True)
    res = await client.search("artificial intelligence", limit=3)
    assert "results" in res
    assert len(res["results"]) == 3
    assert res["results"][0]["title"].startswith("Mock result 1")
    assert "highlights" in res["results"][0]


@pytest.mark.asyncio
async def test_search_mock_freshness_passed_through_shape():
    client = YouSearchClient(mock_mode=True)
    res = await client.search("topic", freshness="day", limit=1)
    assert len(res["results"]) == 1
