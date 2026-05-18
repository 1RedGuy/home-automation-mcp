from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from ..models import Automation, HistoryEntry
from ..simulation import breathe, generate_history
from ..store import JsonStore
from .base import DeviceProvider

logger = logging.getLogger(__name__)


class JsonProvider(DeviceProvider):
    """Full provider backed by data/state.json with on-demand sensor simulation."""

    def __init__(self, store: JsonStore | None = None):
        self._store = store or JsonStore()

    # ── Devices ─────────────────────────────────────────────────────────────

    def list_devices(self, area: str | None = None, type: str | None = None) -> list[dict[str, Any]]:
        data = self._store.load()
        devices = data.devices
        if area:
            devices = [d for d in devices if d.area == area]
        if type:
            devices = [d for d in devices if d.type == type]
        return [{"id": d.id, "name": d.name, "type": d.type, "area": d.area} for d in devices]

    def get_device_state(self, device_id: str) -> dict[str, Any]:
        data = self._store.load()
        device = next((d for d in data.devices if d.id == device_id), None)
        if device is None:
            raise ValueError(f"Device '{device_id}' not found")
        return {
            "id": device.id,
            "name": device.name,
            "type": device.type,
            "area": device.area,
            "state": breathe(device.type, device.id, device.state),
        }

    def set_device_state(self, device_id: str, state: dict[str, Any]) -> dict[str, Any]:
        data = self._store.load()
        device = next((d for d in data.devices if d.id == device_id), None)
        if device is None:
            raise ValueError(f"Device '{device_id}' not found")
        device.state.update(state)
        data.history.append(
            HistoryEntry(device_id=device_id, timestamp=datetime.now(), state=dict(device.state))
        )
        self._store.save(data)
        logger.info("set %s → %s", device_id, state)
        return {"id": device.id, "name": device.name, "type": device.type, "area": device.area, "state": device.state}

    # ── History ──────────────────────────────────────────────────────────────

    def get_device_history(self, device_id: str, hours: int) -> list[dict[str, Any]]:
        data = self._store.load()
        device = next((d for d in data.devices if d.id == device_id), None)
        if device is None:
            raise ValueError(f"Device '{device_id}' not found")

        cutoff = datetime.now() - timedelta(hours=hours)
        stored = [
            {"timestamp": e.timestamp.isoformat(timespec="seconds"), "state": e.state}
            for e in data.history
            if e.device_id == device_id and e.timestamp >= cutoff
        ]

        synthetic = generate_history(device.type, device.id, device.state, hours)
        stored_ts = {e["timestamp"] for e in stored}
        merged = [e for e in synthetic if e["timestamp"] not in stored_ts] + stored
        return sorted(merged, key=lambda e: e["timestamp"])

    # ── Automations ──────────────────────────────────────────────────────────

    def list_automations(self) -> list[dict[str, Any]]:
        return [a.model_dump(mode="json") for a in self._store.load().automations]

    def create_automation(
        self,
        name: str,
        trigger: dict[str, Any],
        action: dict[str, Any],
        condition: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        data = self._store.load()
        automation = Automation(name=name, trigger=trigger, action=action, condition=condition)
        data.automations.append(automation)
        self._store.save(data)
        logger.info("created automation '%s' (%s)", name, automation.id)
        return automation.model_dump(mode="json")

    def delete_automation(self, automation_id: str) -> bool:
        data = self._store.load()
        before = len(data.automations)
        data.automations = [a for a in data.automations if a.id != automation_id]
        if len(data.automations) == before:
            return False
        self._store.save(data)
        logger.info("deleted automation %s", automation_id)
        return True

    # ── Summary ──────────────────────────────────────────────────────────────

    def summarize_state(self, area: str | None = None) -> dict[str, Any]:
        data = self._store.load()
        devices = data.devices if not area else [d for d in data.devices if d.area == area]

        lights = [d for d in devices if d.type == "light"]
        lights_on = [d for d in lights if d.state.get("on")]
        plugs_on = [d for d in devices if d.type == "smart_plug" and d.state.get("on")]
        total_power = sum(d.state.get("power_draw_watts", 0) for d in plugs_on)

        thermostats = [d for d in devices if d.type == "thermostat"]
        avg_temp = (
            round(
                sum(breathe("thermostat", d.id, d.state)["temperature"] for d in thermostats)
                / len(thermostats),
                1,
            )
            if thermostats
            else None
        )

        motion_active = [
            d.area
            for d in devices
            if d.type == "motion_sensor" and breathe("motion_sensor", d.id, d.state).get("motion_detected")
        ]

        return {
            "area": area or "whole_home",
            "total_devices": len(devices),
            "lights": {"on": len(lights_on), "off": len(lights) - len(lights_on)},
            "power_draw_watts": round(total_power, 1),
            "average_temperature": avg_temp,
            "motion_detected_in": motion_active,
            "automations": len(data.automations),
        }
