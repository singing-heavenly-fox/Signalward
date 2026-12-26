from __future__ import annotations

from typing import Any

import httpx


class NotificationService:
    """Discord/Slack webhook dispatcher + in-app alert storage."""

    def __init__(
        self,
        alert_repo=None,
        webhook_url: str | None = None,
    ):
        self.alert_repo = alert_repo
        self.webhook_url = webhook_url

    async def dispatch(self, alert: dict[str, Any]) -> dict[str, Any]:
        stored = None
        if self.alert_repo is not None:
            stored = self.alert_repo.create_alert(alert)
        sent = False
        if self.webhook_url:
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        self.webhook_url,
                        json={
                            "text": (
                                f"*Signalward Alert*: {alert.get('title', 'Untitled')}\n"
                                f"{alert.get('summary', '')}"
                            )
                        },
                    )
                    sent = resp.status_code < 300
            except Exception:  # pragma: no cover - network failure is non-fatal
                sent = False
        return {
            "stored": stored is not None,
            "webhook_sent": sent,
            "alert": stored or alert,
        }
