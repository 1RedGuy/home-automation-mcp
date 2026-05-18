from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Device(BaseModel):
    id: str
    name: str
    type: str  # light | smart_plug | thermostat | motion_sensor
    area: str
    state: dict[str, Any]


class HistoryEntry(BaseModel):
    device_id: str
    timestamp: datetime
    state: dict[str, Any]


class Automation(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str
    trigger: dict[str, Any]
    action: dict[str, Any]
    condition: dict[str, Any] | None = None
    enabled: bool = True
    created_at: datetime = Field(default_factory=datetime.now)


class StoreSchema(BaseModel):
    devices: list[Device]
    history: list[HistoryEntry]
    automations: list[Automation]
