from __future__ import annotations

import difflib


def unified_diff(
    a: str,
    b: str,
    fromfile: str = "previous",
    tofile: str = "current",
    context: int = 3,
) -> str:
    """Produce a unified diff between two text strings."""
    a_lines = a.splitlines(keepends=True)
    b_lines = b.splitlines(keepends=True)
    diff = difflib.unified_diff(
        a_lines, b_lines, fromfile=fromfile, tofile=tofile, lineterm="", n=context
    )
    return "".join(diff)


def safe_truncate(text: str, max_chars: int = 8000) -> str:
    """Truncate text to max_chars, cutting on a newline boundary when possible."""
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    last_newline = cut.rfind("\n")
    if last_newline == -1:
        return cut + "\n[truncated]"
    return cut[:last_newline] + "\n[truncated]"
