from __future__ import annotations

import difflib
from typing import Any

from utils.diffing import safe_truncate, unified_diff


class ChangeDetector:
    """Compares content against the latest snapshot and produces a unified diff."""

    def __init__(self, threshold: float = 0.0):
        self.threshold = threshold

    def detect(self, previous: str | None, current: str) -> dict[str, Any]:
        if previous is None or previous.strip() == "":
            return {
                "changed": True,
                "reason": "baseline",
                "diff": "",
                "diff_truncated": safe_truncate("", 8000),
                "similarity": 0.0,
            }
        diff = unified_diff(previous, current)
        changed = len(diff.strip()) > 0
        similarity = self._similarity(previous, current)
        is_significant = changed and (
            self.threshold <= 0 or similarity < (1 - self.threshold)
        )
        return {
            "changed": is_significant,
            "reason": "content_change" if changed else "no_change",
            "diff": diff,
            "diff_truncated": safe_truncate(diff, 8000),
            "similarity": round(similarity, 4),
        }

    @staticmethod
    def _similarity(a: str, b: str) -> float:
        if not a and not b:
            return 1.0
        if not a or not b:
            return 0.0
        return difflib.SequenceMatcher(None, a, b).ratio()
