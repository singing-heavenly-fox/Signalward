from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from services.change_detector import ChangeDetector  # noqa: E402
from services.content_service import ContentService  # noqa: E402
from services.discovery_service import DiscoveryService  # noqa: E402
from services.notification_service import NotificationService  # noqa: E402
from services.pipeline_service import PipelineService  # noqa: E402
from services.relevance_service import RelevanceService  # noqa: E402


class FakeContentService(ContentService):
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.calls = []

    async def fetch(self, url: str):  # noqa: ARG002
        self.calls.append(url)
        markdown = self.pages.get(url, "")
        from utils.hashing import sha256_hash
        from utils.normalization import normalize_markdown

        normalized = normalize_markdown(markdown)
        return {
            "url": url,
            "title": "T",
            "markdown": normalized,
            "hash": sha256_hash(normalized),
            "raw": {},
        }


class FakeSnapshotRepo:
    def __init__(self):
        self.snapshots = {}
        self.latest = None

    def get_latest(self, monitor_id):  # noqa: ARG002
        return self.latest

    def create(self, monitor_id, url, markdown, content_hash):  # noqa: ARG002
        self.snapshots[monitor_id] = {"url": url, "hash": content_hash}
        self.latest = {"markdown": markdown}
        return 1


class FakeAlertRepo:
    def __init__(self):
        self.alerts = []

    def create_alert(self, alert):  # noqa: ARG002
        self.alerts.append(alert)
        return {"id": len(self.alerts), **alert}


@pytest.mark.asyncio
async def test_pipeline_baseline_then_no_change():
    pages = {"https://example.com/page": "stable baseline content\nline two\n"}
    content = FakeContentService(pages)
    snap_repo = FakeSnapshotRepo()
    alert_repo = FakeAlertRepo()
    pipe = PipelineService(
        discovery=DiscoveryService(),
        content=content,
        detector=ChangeDetector(),
        relevance=RelevanceService(),
        notification=NotificationService(alert_repo=alert_repo, webhook_url=None),
    )

    monitor = {"id": 1, "target": "https://example.com/page", "keywords": ["stable"]}

    # First run: baseline -> changed
    r1 = await pipe.run_monitor(monitor, snapshot_repo=snap_repo, alert_repo=alert_repo)
    assert r1["changed"] is True
    assert r1["reason"] == "baseline"

    # Second run: identical content -> no change
    r2 = await pipe.run_monitor(monitor, snapshot_repo=snap_repo, alert_repo=alert_repo)
    assert r2["changed"] is False
    assert r2["reason"] == "no_change"
    assert len(alert_repo.alerts) == 1  # baseline alert only


@pytest.mark.asyncio
async def test_pipeline_simulate_detects_change():
    pages = {
        "https://example.com/page": "version A\nstable line\n",
        "https://example.com/page-changed": "version A\nstable line\nCHANGED: new regulation\n",
    }
    content = FakeContentService(pages)
    snap_repo = FakeSnapshotRepo()
    alert_repo = FakeAlertRepo()
    pipe = PipelineService(
        discovery=DiscoveryService(),
        content=content,
        detector=ChangeDetector(),
        relevance=RelevanceService(),
        notification=NotificationService(alert_repo=alert_repo, webhook_url=None),
    )

    # Establish baseline on version A
    mon_a = {"id": 2, "target": "https://example.com/page", "keywords": ["stable"]}
    await pipe.run_monitor(mon_a, snapshot_repo=snap_repo, alert_repo=alert_repo)

    # Simulate a change on a changed page
    mon_b = {
        "id": 3,
        "target": "https://example.com/page-changed",
        "keywords": ["stable", "regulation"],
    }
    res = await pipe.simulate(mon_b, snapshot_repo=snap_repo, alert_repo=alert_repo)
    assert res["changed"] is True
    assert "CHANGED" in res["diff"]
    assert res["alert"] is not None
    assert res["alert"]["severity"] == "high"
