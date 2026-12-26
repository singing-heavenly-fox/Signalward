from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from services.change_detector import ChangeDetector  # noqa: E402
from services.relevance_service import RelevanceService  # noqa: E402
from utils.hashing import sha256_hash  # noqa: E402
from utils.normalization import normalize_markdown  # noqa: E402


def test_normalization_strips_volatile_timestamps():
    raw = "Stable content\nLast updated: 2026-01-01\nMore stable\nGenerated at 12:00 PM\n"
    cleaned = normalize_markdown(raw)
    assert "Last updated" not in cleaned
    assert "Generated at" not in cleaned
    assert "Stable content" in cleaned
    assert "More stable" in cleaned


def test_normalization_collapses_blank_lines():
    raw = "A\n\n\n\nB\n"
    assert normalize_markdown(raw) == "A\nB"


def test_sha256_deterministic():
    assert sha256_hash("hello") == sha256_hash("hello")
    assert sha256_hash("hello") != sha256_hash("world")


def test_change_detector_baseline_is_changed():
    det = ChangeDetector()
    res = det.detect(None, "some content")
    assert res["changed"] is True
    assert res["reason"] == "baseline"


def test_change_detector_no_change_when_identical():
    det = ChangeDetector()
    res = det.detect("same content\nline two", "same content\nline two")
    assert res["changed"] is False
    assert res["reason"] == "no_change"
    assert res["similarity"] == 1.0


def test_change_detector_produces_unified_diff():
    det = ChangeDetector()
    res = det.detect("line one\nline two\n", "line one\nline two changed\n")
    assert res["changed"] is True
    assert "-line two" in res["diff"]
    assert "+line two changed" in res["diff"]


def test_change_detector_diff_truncation():
    det = ChangeDetector()
    long = "\n".join(f"line {i}" for i in range(5000))
    res = det.detect("start\n" + long, "start\n" + long + "\nadded tail")
    assert len(res["diff_truncated"]) <= 8000


def test_relevance_tier2_keyword_hits():
    rel = RelevanceService()
    out = rel.tier2_filter("The new AI regulation passed today.", keywords=["AI", "regulation"])
    assert out["relevant"] is True
    assert "AI" in out["keyword_hits"] or "regulation" in out["keyword_hits"]


def test_relevance_tier2_no_keywords_means_not_relevant():
    rel = RelevanceService()
    out = rel.tier2_filter("cookie newsletter subscribe", keywords=["AI"])
    assert out["relevant"] is False
    assert out["keyword_hits"] == []
    assert "cookie" in out["noise_hits"]
