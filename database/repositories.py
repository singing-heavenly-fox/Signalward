from __future__ import annotations

import json
import sqlite3
from typing import Any


class BaseRepo:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn


class MonitorRepo(BaseRepo):
    def create(self, monitor: dict[str, Any]) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO monitors (name, target, monitor_type, keywords, interval_seconds, active)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                monitor["name"],
                monitor["target"],
                monitor["monitor_type"],
                json.dumps(monitor.get("keywords", [])),
                int(monitor.get("interval_seconds", 3600)),
                1 if monitor.get("active", True) else 0,
            ),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def get(self, monitor_id: int) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT * FROM monitors WHERE id = ?", (monitor_id,)
        ).fetchone()
        return self._row_to_dict(row) if row else None

    def list_all(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM monitors ORDER BY created_at DESC, id DESC"
        ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def list_active(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM monitors WHERE active = 1 ORDER BY created_at DESC, id DESC"
        ).fetchall()
        return [self._row_to_dict(r) for r in rows]

    def update(self, monitor_id: int, fields: dict[str, Any]) -> bool:
        if not fields:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in fields)
        values: list[Any] = []
        for k, v in fields.items():
            if k == "keywords" and isinstance(v, list):
                values.append(json.dumps(v))
            elif k == "active" and isinstance(v, bool):
                values.append(1 if v else 0)
            else:
                values.append(v)
        values.append(monitor_id)
        cur = self.conn.execute(
            f"UPDATE monitors SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            values,
        )
        self.conn.commit()
        return cur.rowcount > 0

    def delete(self, monitor_id: int) -> bool:
        cur = self.conn.execute("DELETE FROM monitors WHERE id = ?", (monitor_id,))
        self.conn.commit()
        return cur.rowcount > 0

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        d = dict(row)
        if isinstance(d.get("keywords"), str):
            try:
                d["keywords"] = json.loads(d["keywords"])
            except Exception:
                d["keywords"] = []
        d["active"] = bool(d.get("active"))
        return d


class SnapshotRepo(BaseRepo):
    def create(
        self, monitor_id: int, url: str, markdown: str, content_hash: str
    ) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO snapshots (monitor_id, url, content_hash, markdown)
            VALUES (?, ?, ?, ?)
            """,
            (monitor_id, url, content_hash, markdown),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def get_latest(self, monitor_id: int) -> dict[str, Any] | None:
        row = self.conn.execute(
            """
            SELECT * FROM snapshots
            WHERE monitor_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT 1
            """,
            (monitor_id,),
        ).fetchone()
        return dict(row) if row else None

    def list_for_monitor(
        self, monitor_id: int, limit: int = 10
    ) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT * FROM snapshots
            WHERE monitor_id = ?
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (monitor_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


class AlertRepo(BaseRepo):
    def create_alert(self, alert: dict[str, Any]) -> dict[str, Any]:
        cur = self.conn.execute(
            """
            INSERT INTO alerts (monitor_id, url, title, summary, severity, diff, read)
            VALUES (?, ?, ?, ?, ?, ?, 0)
            """,
            (
                alert.get("monitor_id"),
                alert.get("url", ""),
                alert.get("title", ""),
                alert.get("summary", ""),
                alert.get("severity", "medium"),
                alert.get("diff", ""),
            ),
        )
        self.conn.commit()
        return self.get(int(cur.lastrowid))

    def get(self, alert_id: int) -> dict[str, Any] | None:
        row = self.conn.execute(
            "SELECT * FROM alerts WHERE id = ?", (alert_id,)
        ).fetchone()
        return dict(row) if row else None

    def list_all(self, unread_only: bool = False) -> list[dict[str, Any]]:
        if unread_only:
            rows = self.conn.execute(
                "SELECT * FROM alerts WHERE read = 0 ORDER BY created_at DESC, id DESC"
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM alerts ORDER BY created_at DESC, id DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def mark_read(self, alert_id: int, read: bool = True) -> bool:
        cur = self.conn.execute(
            "UPDATE alerts SET read = ? WHERE id = ?", (1 if read else 0, alert_id)
        )
        self.conn.commit()
        return cur.rowcount > 0

    def stats(self) -> dict[str, int]:
        total = self.conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        unread = self.conn.execute(
            "SELECT COUNT(*) FROM alerts WHERE read = 0"
        ).fetchone()[0]
        return {"total": int(total), "unread": int(unread)}


class TelemetryRepo(BaseRepo):
    def log(
        self, monitor_id: int | None, event: str, payload: dict[str, Any] | None = None
    ) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO telemetry (monitor_id, event, payload)
            VALUES (?, ?, ?)
            """,
            (monitor_id, event, json.dumps(payload or {})),
        )
        self.conn.commit()
        return int(cur.lastrowid)
