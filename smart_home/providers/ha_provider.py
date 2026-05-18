"""
HomeAssistantProvider — stub for a real Home Assistant backend.

Every method documents the exact HA REST API call that replaces it.
HA REST API reference: https://developers.home-assistant.io/docs/api/rest/
Authentication: generate a long-lived access token in your HA profile page.

To activate: replace JsonProvider with HomeAssistantProvider in main.py —
no tool code changes required.
"""
from __future__ import annotations

from typing import Any

from .base import DeviceProvider


class HomeAssistantProvider(DeviceProvider):
    """Talks to a live Home Assistant instance via its REST API."""

    def __init__(self, base_url: str, token: str):
        # base_url e.g. "http://homeassistant.local:8123"
        # token: long-lived access token from HA Profile → Security
        self._base = base_url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        # httpx is a drop-in requests replacement with keep-alive and timeouts
        import httpx
        self._client = httpx.Client(base_url=self._base, headers=self._headers, timeout=10)

    # ── Devices ─────────────────────────────────────────────────────────────

    def list_devices(self, area: str | None = None, type: str | None = None) -> list[dict[str, Any]]:
        # GET /api/states → list of all entity state objects
        # Each entity_id encodes the type as a domain prefix: "light.", "sensor.", "switch."
        # Area filtering: cross-reference GET /api/config/area_registry
        # Example response entity: {"entity_id": "light.bedroom_ceiling", "state": "on", "attributes": {...}}
        raise NotImplementedError(
            "GET /api/states, filter by entity_id domain for type, join area_registry for area"
        )

    def get_device_state(self, device_id: str) -> dict[str, Any]:
        # GET /api/states/{entity_id}
        # e.g. GET /api/states/light.living_room_ceiling_light
        # Returns: {"entity_id": "...", "state": "on", "attributes": {"brightness": 204, ...}}
        raise NotImplementedError("GET /api/states/{device_id}")

    def set_device_state(self, device_id: str, state: dict[str, Any]) -> dict[str, Any]:
        # POST /api/services/{domain}/{service}
        # Domain comes from the entity_id prefix (e.g. "light" from "light.bedroom_lamp")
        # Service depends on desired state:
        #   lights  → light/turn_on (brightness 0-255, color_temp), light/turn_off
        #   switches → switch/turn_on, switch/turn_off
        #   climate  → climate/set_temperature, climate/set_hvac_mode
        # Payload: {"entity_id": "light.bedroom_lamp", "brightness": 204}
        raise NotImplementedError(
            "POST /api/services/{domain}/{service} with entity_id + mapped state params"
        )

    def get_device_history(self, device_id: str, hours: int) -> list[dict[str, Any]]:
        # GET /api/history/period/{start_time}?filter_entity_id={entity_id}&end_time={end_time}
        # start_time and end_time are ISO 8601 strings
        # Returns a list of lists — one inner list per entity_id
        # Each item: {"entity_id": "...", "state": "on", "last_changed": "...", "attributes": {...}}
        raise NotImplementedError(
            "GET /api/history/period/{start_time}?filter_entity_id={device_id}&end_time={end_time}"
        )

    # ── Automations ──────────────────────────────────────────────────────────

    def list_automations(self) -> list[dict[str, Any]]:
        # GET /api/states → filter for entities whose entity_id starts with "automation."
        # Each automation entity: {"entity_id": "automation.morning_lights", "state": "on", "attributes": {...}}
        raise NotImplementedError("GET /api/states, filter entity_id startswith 'automation.'")

    def create_automation(
        self,
        name: str,
        trigger: dict[str, Any],
        action: dict[str, Any],
        condition: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        # POST /api/config/automation/config/{automation_id}
        # Payload (HA automation schema):
        # {
        #   "alias": name,
        #   "trigger": [trigger],       # HA trigger format
        #   "condition": [condition],   # optional
        #   "action": [action],         # HA action format
        #   "mode": "single"
        # }
        # Then POST /api/services/automation/reload to activate
        raise NotImplementedError(
            "POST /api/config/automation/config/{id} then POST /api/services/automation/reload"
        )

    def delete_automation(self, automation_id: str) -> bool:
        # DELETE /api/config/automation/config/{automation_id}
        # Returns 200 on success, 404 if not found
        raise NotImplementedError("DELETE /api/config/automation/config/{automation_id}")

    def summarize_state(self, area: str | None = None) -> dict[str, Any]:
        # Aggregate multiple GET /api/states calls:
        #   - filter light.* entities for on/off counts
        #   - filter switch.* + sensor.power* for power totals
        #   - filter climate.* for temperature readings
        #   - filter binary_sensor.motion* for motion state
        # Optionally filter all by area via area_registry
        raise NotImplementedError(
            "Aggregate GET /api/states by domain, join area_registry, compute summaries"
        )
