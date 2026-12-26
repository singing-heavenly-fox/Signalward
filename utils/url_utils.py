from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

UTM_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "utm_id",
    "utm_sid",
    "utm_reader",
}


def canonicalize_url(url: str) -> str:
    """Canonicalize a URL: lowercase scheme/host, strip UTM params, fragments, trailing slash."""
    parsed = urlparse(url.strip())
    scheme = parsed.scheme.lower() or "https"
    netloc = parsed.netloc.lower()
    path = parsed.path or "/"

    # Handle scheme-less URLs like "example.com/page"
    if not netloc and path:
        segments = path.lstrip("/").split("/", 1)
        netloc = segments[0].lower()
        path = "/" + segments[1] if len(segments) > 1 else "/"

    if not path.startswith("/"):
        path = "/" + path
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")

    query_pairs = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in UTM_PARAMS
    ]
    query = urlencode(query_pairs)
    return urlunparse((scheme, netloc, path, "", query, ""))
