from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config import get_settings
from database.connection import get_connection, init_db
from routes.alert_routes import router as alert_router
from routes.dashboard_routes import router as dashboard_router
from routes.monitor_routes import router as monitor_router
from scheduler.monitoring_jobs import scan_due_monitors
from scheduler.scheduler import SchedulerManager
from services.change_detector import ChangeDetector
from services.content_service import ContentService
from services.discovery_service import DiscoveryService
from services.notification_service import NotificationService
from services.pipeline_service import PipelineService
from services.relevance_service import RelevanceService
from services.you_contents import YouContentsClient
from services.you_research import YouResearchClient
from services.you_search import YouSearchClient

scheduler_mgr = SchedulerManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_db(settings.get("DB_PATH", "signalward.db"))
    scheduler_mgr.start()

    # Wire up the periodic monitoring job. Repositories are created per run from
    # the shared connection so each job iteration has a fresh repo view.
    conn = get_connection(settings.get("DB_PATH", "signalward.db"))
    mock_mode = settings.get("MOCK_MODE", False)
    search_client = YouSearchClient(mock_mode=mock_mode)
    contents_client = YouContentsClient(mock_mode=mock_mode)
    research_client = YouResearchClient(mock_mode=mock_mode)
    pipeline = PipelineService(
        discovery=DiscoveryService(search_client=search_client),
        content=ContentService(contents_client=contents_client),
        detector=ChangeDetector(),
        relevance=RelevanceService(research_client=research_client),
        notification=NotificationService(
            alert_repo=None,
            webhook_url=settings.get("WEBHOOK_URL") or "",
        ),
    )

    async def _monitor_scan_job():
        from database.repositories import AlertRepo, MonitorRepo, SnapshotRepo

        await scan_due_monitors(
            pipeline,
            MonitorRepo(conn),
            SnapshotRepo(conn),
            AlertRepo(conn),
        )

    scheduler_mgr.add_job(
        _monitor_scan_job,
        "interval",
        seconds=60,
        id="monitor_scan",
        replace_existing=True,
    )
    try:
        yield
    finally:
        scheduler_mgr.shutdown()
        conn.close()


app = FastAPI(title="Signalward", lifespan=lifespan)

app.include_router(dashboard_router)
app.include_router(monitor_router)
app.include_router(alert_router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/api/health")
async def health():
    settings = get_settings()
    return {"status": "ok", "mock_mode": settings.get("MOCK_MODE", False)}
