from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from config import get_settings
from database.connection import get_connection
from database.repositories import AlertRepo, MonitorRepo

router = APIRouter()


def _templates():
    from fastapi.templating import Jinja2Templates

    return Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return _templates().TemplateResponse("index.html", {"request": request})


@router.get("/api/health")
async def health():
    settings = get_settings()
    return {"status": "ok", "mock_mode": settings.get("MOCK_MODE", False)}


@router.get("/api/stats")
async def stats():
    settings = get_settings()
    conn = get_connection(settings.get("DB_PATH", "signalward.db"))
    try:
        monitor_repo = MonitorRepo(conn)
        alert_repo = AlertRepo(conn)
        alert_stats = alert_repo.stats()
        return {
            "total_monitors": len(monitor_repo.list_all()),
            "active_monitors": len(monitor_repo.list_active()),
            "total_alerts": alert_stats["total"],
            "unread_alerts": alert_stats["unread"],
        }
    finally:
        conn.close()
