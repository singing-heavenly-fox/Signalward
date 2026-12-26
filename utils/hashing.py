from __future__ import annotations

import hashlib


def sha256_hash(text: str) -> str:
    """Return the SHA-256 hex digest of a string."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hash_content(content: str) -> str:
    """Alias for sha256_hash kept for readability in the pipeline."""
    return sha256_hash(content)
