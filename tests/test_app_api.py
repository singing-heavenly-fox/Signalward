from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

import config  # noqa: E402
from app import app  # noqa: E402


def test_app_end_to_end(tmp_path, monkeypatch):
    db_file = tmp_path / "test_signalward.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    monkeypatch.setenv("MOCK_MODE", "true")
    config.get_settings.cache_clear()

    try:
        with TestClient(app) as client:
            # Dashboard & static assets
            r = client.get("/")
            assert r.status_code == 200
            assert "Signalward" in r.text

            svg = client.get("/static/assets/logo.svg")
            assert svg.status_code == 200
            assert svg.text.lstrip().startswith("<svg")

            # Health & initial stats
            health = client.get("/api/health").json()
            assert health == {"status": "ok", "mock_mode": True}

            stats = client.get("/api/stats").json()
            assert stats["total_monitors"] == 0

            # Create URL monitor without keywords
            created = client.post(
                "/api/monitors",
                json={
                    "name": "Example Pricing",
                    "target": "https://example.com/pricing",
                    "monitor_type": "url",
                    "keywords": [],
                    "interval_seconds": 3600,
                },
            )
            assert created.status_code == 201
            mid = created.json()["id"]

            # Create Topic monitor
            topic = client.post(
                "/api/monitors",
                json={
                    "name": "AI Regulation",
                    "target": "AI regulation updates",
                    "monitor_type": "topic",
                    "keywords": ["AI", "regulation"],
                    "interval_seconds": 3600,
                },
            )
            assert topic.status_code == 201

            # Check monitor -> baseline
            chk1 = client.post("/api/check", json={"monitor_id": mid})
            assert chk1.status_code == 200
            assert chk1.json()["changed"] is True
            assert chk1.json()["reason"] == "baseline"

            # Check again -> no change
            chk2 = client.post("/api/check", json={"monitor_id": mid})
            assert chk2.status_code == 200
            assert chk2.json()["changed"] is False

            # Simulate change -> produces unified diff and alert
            sim = client.post("/api/simulate", json={"monitor_id": mid})
            assert sim.status_code == 200
            sim_data = sim.json()["simulation"]
            assert sim_data["changed"] is True
            assert "--- previous\n+++ current\n" in sim_data["diff"]
            assert sim_data["alert"] is not None

            # Alerts list, diff, and mark read
            alerts = client.get("/api/alerts").json()
            assert len(alerts) >= 2
            aid = alerts[0]["id"]

            diff_res = client.get(f"/api/alerts/{aid}/diff")
            assert diff_res.status_code == 200
            assert "--- previous" in diff_res.json()["diff"]

            read_res = client.patch(f"/api/alerts/{aid}/read", json={"read": True})
            assert read_res.status_code == 200
            assert read_res.json() == {"id": aid, "read": True}

            # Pause & delete monitor
            upd = client.patch(f"/api/monitors/{mid}", json={"active": False})
            assert upd.status_code == 200
            assert upd.json()["active"] is False

            deleted = client.delete(f"/api/monitors/{mid}")
            assert deleted.status_code == 204
    finally:
        config.get_settings.cache_clear()
