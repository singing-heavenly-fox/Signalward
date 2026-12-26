from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class MonitorCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    target: str = Field(..., min_length=1, max_length=500)
    monitor_type: str = Field("url", pattern="^(url|topic)$")
    keywords: list[str] = Field(default_factory=list)
    interval_seconds: int = Field(3600, ge=60, le=86400)
    active: bool = True


class MonitorUpdate(BaseModel):
    name: str | None = None
    target: str | None = None
    monitor_type: str | None = Field(None, pattern="^(url|topic)$")
    keywords: list[str] | None = None
    interval_seconds: int | None = Field(None, ge=60, le=86400)
    active: bool | None = None


class MonitorOut(BaseModel):
    id: int
    name: str
    target: str
    monitor_type: str
    keywords: list[str]
    interval_seconds: int
    active: bool
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


class SnapshotOut(BaseModel):
    id: int
    monitor_id: int | None = None
    url: str
    content_hash: str
    created_at: str

    model_config = {"from_attributes": True}


class AlertOut(BaseModel):
    id: int
    monitor_id: int | None = None
    url: str
    title: str
    summary: str
    severity: str
    diff: str
    read: bool
    created_at: str

    model_config = {"from_attributes": True}


class AlertRead(BaseModel):
    read: bool


class CheckResponse(BaseModel):
    monitor_id: int | None = None
    url: str
    changed: bool
    diff: str
    relevance: dict[str, Any]
    alert: dict[str, Any] | None = None


class Stats(BaseModel):
    total_monitors: int
    active_monitors: int
    total_alerts: int
    unread_alerts: int


class Health(BaseModel):
    status: str
    mock_mode: bool
