from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException

from config import get_settings
from database.connection import get_connection
from database.models import AlertRead
from database.repositories import AlertRepo

router = APIRouter()


def _conn():
    settings = get_settings()
    return get_connection(settings.get("DB_PATH", "signalward.db"))


@router.get("/api/alerts")
def list_alerts(unread_only: bool = False):
    conn = _conn()
    try:
        return AlertRepo(conn).list_all(unread_only=unread_only)
    finally:
        conn.close()


@router.get("/api/alerts/{alert_id}/diff")
def get_alert_diff(alert_id: int):
    conn = _conn()
    try:
        alert = AlertRepo(conn).get(alert_id)
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        return {
            "id": alert["id"],
            "diff": alert.get("diff", ""),
            "summary": alert.get("summary", ""),
            "severity": alert.get("severity", "medium"),
        }
    finally:
        conn.close()


@router.patch("/api/alerts/{alert_id}/read")
def mark_alert_read(alert_id: int, payload: AlertRead | None = Body(default=None)):
    conn = _conn()
    try:
        if not AlertRepo(conn).get(alert_id):
            raise HTTPException(status_code=404, detail="Alert not found")
        read = payload.read if payload is not None else True
        AlertRepo(conn).mark_read(alert_id, read)
        return {"id": alert_id, "read": read}
    finally:
        conn.close()
