from __future__ import annotations

import re

_VOLATILE_PATTERNS = [
    re.compile(r"Last updated:.*", re.IGNORECASE),
    re.compile(r"Generated at.*", re.IGNORECASE),
    re.compile(r"Published:.*", re.IGNORECASE),
    re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\s*(AM|PM)?\b", re.IGNORECASE),
    re.compile(r"Cookie.*", re.IGNORECASE),
    re.compile(r"Subscribe to our newsletter.*", re.IGNORECASE),
    re.compile(r"Powered by.*", re.IGNORECASE),
    re.compile(r"All rights reserved.*", re.IGNORECASE),
]


def normalize_markdown(markdown: str) -> str:
    """Clean page Markdown by removing volatile noise and collapsing blank lines."""
    lines = markdown.splitlines()
    cleaned: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped == "":
            continue
        if any(pattern.search(line) for pattern in _VOLATILE_PATTERNS):
            continue
        cleaned.append(line)
    text = "\n".join(cleaned)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
