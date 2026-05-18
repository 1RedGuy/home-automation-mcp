from __future__ import annotations

import logging

from mcp.server.fastmcp import FastMCP

from smart_home.providers.json_provider import JsonProvider

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s %(name)s %(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger(__name__)

mcp = FastMCP("smart-home")
provider = JsonProvider()


@mcp.tool()
def list_devices(area: str | None = None, type: str | None = None) -> list[dict]:
    """List smart-home devices. Filter by area ('bedroom', 'kitchen', 'living_room', 'bathroom', 'office') or type ('light', 'thermostat', 'smart_plug', 'motion_sensor')."""
    return provider.list_devices(area=area, type=type)


@mcp.tool()
def get_device_state(device_id: str) -> dict:
    """Get the live state of a device. Temperature, humidity, and motion are simulated in real time — each call may differ slightly."""
    try:
        return provider.get_device_state(device_id)
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool()
def set_device_state(device_id: str, state: dict) -> dict:
    """Update a device's state and persist it.
    Light example: {"on": true, "brightness": 80}
    Thermostat example: {"target_temp": 22.0, "mode": "heat"}
    Plug example: {"on": false}
    """
    try:
        return provider.set_device_state(device_id, state)
    except ValueError as e:
        return {"error": str(e)}


@mcp.tool()
def get_device_history(device_id: str, hours: int = 24) -> list[dict]:
    """Return time-series state history for a device over the last N hours.
    Thermostats, motion sensors, and smart plugs include synthetic 15-minute-interval readings.
    """
    try:
        return provider.get_device_history(device_id, hours)
    except ValueError as e:
        return [{"error": str(e)}]


@mcp.tool()
def list_automations() -> list[dict]:
    """List all registered smart-home automations."""
    return provider.list_automations()


@mcp.tool()
def create_automation(name: str, trigger: dict, action: dict, condition: dict | None = None) -> dict:
    """Create a new automation and persist it.

    trigger examples:
      {"type": "time", "time": "07:00"}
      {"type": "motion", "device_id": "living_room_motion"}

    action example:
      {"device_id": "bedroom_ceiling_light", "state": {"on": true, "brightness": 60}}

    condition example (optional):
      {"type": "state", "device_id": "bedroom_motion", "attribute": "motion_detected", "value": false}
    """
    return provider.create_automation(name=name, trigger=trigger, action=action, condition=condition)


@mcp.tool()
def delete_automation(automation_id: str) -> dict:
    """Delete an automation by its ID. Returns {"deleted": true} on success."""
    deleted = provider.delete_automation(automation_id)
    if deleted:
        return {"deleted": True}
    return {"deleted": False, "error": f"No automation with id '{automation_id}'"}


@mcp.tool()
def summarize_state(area: str | None = None) -> dict:
    """Get a snapshot summary of the smart home: lights on/off count, total power draw in watts, average temperature, and which areas have motion. Optionally scope to one area."""
    return provider.summarize_state(area=area)


if __name__ == "__main__":
    logger.info("starting smart-home MCP server")
    mcp.run()
