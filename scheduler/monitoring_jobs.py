from __future__ import annotations

import logging

logger = logging.getLogger("signalward.jobs")


async def scan_due_monitors(
    pipeline,
    monitor_repo,
    snapshot_repo,
    alert_repo,
) -> None:
    """Periodic job: scan all due active monitors and run the pipeline."""
    monitors = monitor_repo.list_active()
    for monitor in monitors:
        try:
            await pipeline.run_monitor(
                monitor,
                snapshot_repo=snapshot_repo,
                alert_repo=alert_repo,
            )
        except Exception:  # pragma: no cover - one bad monitor should not stop the scan
            logger.exception("Monitor %s scan failed", monitor.get("id"))
