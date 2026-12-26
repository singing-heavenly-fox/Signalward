from __future__ import annotations

from typing import Any

from .change_detector import ChangeDetector
from .content_service import ContentService
from .discovery_service import DiscoveryService
from .notification_service import NotificationService
from .relevance_service import RelevanceService


class PipelineService:
    """End-to-end monitor execution and live demo simulation."""

    def __init__(
        self,
        discovery: DiscoveryService | None = None,
        content: ContentService | None = None,
        detector: ChangeDetector | None = None,
        relevance: RelevanceService | None = None,
        notification: NotificationService | None = None,
    ):
        self.discovery = discovery or DiscoveryService()
        self.content = content or ContentService()
        self.detector = detector or ChangeDetector()
        self.relevance = relevance or RelevanceService()
        self.notification = notification or NotificationService()

    async def run_monitor(
        self,
        monitor: dict[str, Any],
        snapshot_repo=None,
        alert_repo=None,
    ) -> dict[str, Any]:
        """Execute one full monitor cycle: resolve -> fetch -> detect -> alert."""
        target = monitor.get("target", "")
        url = await self.discovery.resolve_url(target)
        fetched = await self.content.fetch(url)

        previous_markdown = None
        if snapshot_repo is not None:
            latest = snapshot_repo.get_latest(monitor.get("id"))
            if latest is not None:
                previous_markdown = latest.get("markdown")

        result = self.detector.detect(previous_markdown, fetched["markdown"])
        relevance = self.relevance.tier2_filter(
            fetched["markdown"], monitor.get("keywords", [])
        )

        alert = None
        if result["changed"] and relevance.get("relevant"):
            summary = (
                result["diff_truncated"][:500]
                if result["diff_truncated"]
                else "Initial baseline snapshot captured."
            )
            alert = {
                "monitor_id": monitor.get("id"),
                "url": url,
                "title": fetched.get("title") or monitor.get("name") or url,
                "summary": summary,
                "severity": "high" if relevance["score"] > 0.7 else "medium",
                "diff": result["diff_truncated"],
            }
            self.notification.alert_repo = alert_repo
            await self.notification.dispatch(alert)

        if snapshot_repo is not None:
            snapshot_repo.create(
                monitor.get("id"), url, fetched["markdown"], fetched["hash"]
            )

        return {
            "monitor_id": monitor.get("id"),
            "url": url,
            "changed": result["changed"],
            "reason": result["reason"],
            "diff": result["diff_truncated"],
            "similarity": result["similarity"],
            "relevance": relevance,
            "alert": alert,
        }

    async def simulate(
        self,
        monitor: dict[str, Any],
        snapshot_repo=None,
        alert_repo=None,
    ) -> dict[str, Any]:
        """Live demo simulation (baseline -> check)."""
        return await self.run_monitor(
            monitor, snapshot_repo=snapshot_repo, alert_repo=alert_repo
        )
