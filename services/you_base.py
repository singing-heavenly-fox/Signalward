from __future__ import annotations

import asyncio
from typing import Any

import httpx


class YouBaseClient:
    """Shared async httpx client for all You.com API calls."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = "",
        mock_mode: bool | None = None,
    ):
        self.api_key = api_key
        self.base_url = base_url
        # Auto-enable mock mode when no API key is configured, unless explicitly set.
        self.mock_mode = (
            mock_mode if mock_mode is not None else (not bool(api_key))
        )
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=30.0)
        return self._client

    async def close(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        return headers

    async def post(
        self, path: str, payload: dict[str, Any], retries: int = 2
    ) -> dict[str, Any]:
        url = (
            f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"
            if self.base_url
            else path
        )
        client = await self._get_client()
        last_exc: Exception | None = None
        for attempt in range(retries + 1):
            try:
                resp = await client.post(url, json=payload, headers=self._headers())
                resp.raise_for_status()
                return resp.json()
            except (httpx.HTTPStatusError, httpx.RequestError) as exc:
                last_exc = exc
                if attempt < retries:
                    await asyncio.sleep(0.5 * (attempt + 1))
        raise last_exc if last_exc else RuntimeError("request failed")
