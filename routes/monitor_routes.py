from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from config import get_settings
from database.connection import get_connection
from database.models import MonitorCreate, MonitorOut, MonitorUpdate
from database.repositories import (
    AlertRepo,
    MonitorRepo,
    SnapshotRepo,
)
from services.change_detector import ChangeDetector
from services.content_service import ContentService
from services.discovery_service import DiscoveryService
from services.notification_service import NotificationService
from services.pipeline_service import PipelineService
from services.relevance_service import RelevanceService
from services.you_contents import YouContentsClient
from services.you_research import YouResearchClient
from services.you_search import YouSearchClient

router = APIRouter()


def _conn():
    settings = get_settings()
    return get_connection(settings.get("DB_PATH", "signalward.db"))


def _pipeline(conn):
    settings = get_settings()
    mock_mode = settings.get("MOCK_MODE", False)
    search_client = YouSearchClient(mock_mode=mock_mode)
    contents_client = YouContentsClient(mock_mode=mock_mode)
    research_client = YouResearchClient(mock_mode=mock_mode)
    return PipelineService(
        discovery=DiscoveryService(search_client=search_client),
        content=ContentService(contents_client=contents_client),
        detector=ChangeDetector(),
        relevance=RelevanceService(research_client=research_client),
        notification=NotificationService(
            alert_repo=AlertRepo(conn), webhook_url=settings.get("WEBHOOK_URL") or ""
        ),
    )


@router.get("/api/monitors", response_model=list[MonitorOut])
def list_monitors():
    conn = _conn()
    try:
        return MonitorRepo(conn).list_all()
    finally:
        conn.close()


@router.post("/api/monitors", response_model=MonitorOut, status_code=201)
def create_monitor(payload: MonitorCreate):
    conn = _conn()
    try:
        repo = MonitorRepo(conn)
        mid = repo.create(payload.model_dump())
        return repo.get(mid)
    finally:
        conn.close()


@router.get("/api/monitors/{monitor_id}", response_model=MonitorOut)
def get_monitor(monitor_id: int):
    conn = _conn()
    try:
        monitor = MonitorRepo(conn).get(monitor_id)
        if not monitor:
            raise HTTPException(status_code=404, detail="Monitor not found")
        return monitor
    finally:
        conn.close()


@router.patch("/api/monitors/{monitor_id}", response_model=MonitorOut)
def update_monitor(monitor_id: int, payload: MonitorUpdate):
    conn = _conn()
    try:
        repo = MonitorRepo(conn)
        if not repo.get(monitor_id):
            raise HTTPException(status_code=404, detail="Monitor not found")
        fields = {
            k: v
            for k, v in payload.model_dump(exclude_unset=True).items()
            if v is not None
        }
        repo.update(monitor_id, fields)
        return repo.get(monitor_id)
    finally:
        conn.close()


@router.delete("/api/monitors/{monitor_id}", status_code=204)
def delete_monitor(monitor_id: int):
    conn = _conn()
    try:
        if not MonitorRepo(conn).delete(monitor_id):
            raise HTTPException(status_code=404, detail="Monitor not found")
    finally:
        conn.close()
    return None


@router.post("/api/check")
async def check_monitor(request: Request):
    body = await request.json()
    monitor_id = body.get("monitor_id")
    conn = _conn()
    try:
        monitor = MonitorRepo(conn).get(monitor_id) if monitor_id else None
        if not monitor:
            monitor = {
                "id": None,
                "target": body.get("target", ""),
                "keywords": body.get("keywords", []),
            }
        result = await _pipeline(conn).run_monitor(
            monitor,
            snapshot_repo=SnapshotRepo(conn),
            alert_repo=AlertRepo(conn),
        )
        return result
    finally:
        conn.close()


@router.post("/api/simulate")
async def simulate_monitor(request: Request):
    body = await request.json()
    monitor_id = body.get("monitor_id")
    conn = _conn()
    try:
        monitor = MonitorRepo(conn).get(monitor_id) if monitor_id else None
        if not monitor:
            monitor = {
                "id": None,
                "target": body.get("target", "https://example.com"),
                "keywords": body.get("keywords", []),
            }
        result = await _pipeline(conn).simulate(
            monitor,
            snapshot_repo=SnapshotRepo(conn),
            alert_repo=AlertRepo(conn),
        )
        return {"simulation": result}
    finally:
        conn.close()
