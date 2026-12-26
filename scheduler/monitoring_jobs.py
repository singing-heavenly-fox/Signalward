from __future__ import annotations

import logging
from datetime import datetime, timezone

logger = logging.getLogger("signalward.jobs")


def _is_due(monitor: dict, latest_snapshot: dict | None) -> bool:
    """Return True if the monitor has no snapshot yet or its interval has elapsed."""
    if not latest_snapshot or not latest_snapshot.get("created_at"):
        return True
    raw_ts = str(latest_snapshot["created_at"]).strip()
    try:
        if "T" in raw_ts:
            last_dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        else:
            last_dt = datetime.strptime(raw_ts, "%Y-%m-%d %H:%M:%S").replace(
                tzinfo=timezone.utc
            )
        if last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    interval = int(monitor.get("interval_seconds", 3600))
    elapsed = (datetime.now(timezone.utc) - last_dt).total_seconds()
    return elapsed >= interval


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
            latest = snapshot_repo.get_latest(monitor.get("id"))
            if not _is_due(monitor, latest):
                continue
            await pipeline.run_monitor(
                monitor,
                snapshot_repo=snapshot_repo,
                alert_repo=alert_repo,
            )
        except Exception:  # pragma: no cover - one bad monitor should not stop the scan
            logger.exception("Monitor %s scan failed", monitor.get("id"))
