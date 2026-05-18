"""Tests for JsonProvider — covers all eight DeviceProvider methods."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from smart_home.providers.json_provider import JsonProvider
from smart_home.store import JsonStore

FIXTURE_STATE = Path(__file__).parent.parent / "data" / "state.json"


@pytest.fixture
def provider(tmp_path: Path) -> JsonProvider:
    state_file = tmp_path / "state.json"
    shutil.copy(FIXTURE_STATE, state_file)
    return JsonProvider(store=JsonStore(state_file))


# ── list_devices ─────────────────────────────────────────────────────────────

def test_list_devices_returns_all(provider: JsonProvider) -> None:
    devices = provider.list_devices()
    assert len(devices) == 17
    assert all({"id", "name", "type", "area"} <= d.keys() for d in devices)


def test_list_devices_filter_by_area(provider: JsonProvider) -> None:
    devices = provider.list_devices(area="bedroom")
    assert len(devices) == 4
    assert all(d["area"] == "bedroom" for d in devices)


def test_list_devices_filter_by_type(provider: JsonProvider) -> None:
    lights = provider.list_devices(type="light")
    assert len(lights) > 0
    assert all(d["type"] == "light" for d in lights)


def test_list_devices_combined_filter(provider: JsonProvider) -> None:
    devices = provider.list_devices(area="office", type="light")
    assert len(devices) == 2
    assert all(d["area"] == "office" and d["type"] == "light" for d in devices)


# ── get_device_state ─────────────────────────────────────────────────────────

def test_get_device_state_has_expected_fields(provider: JsonProvider) -> None:
    result = provider.get_device_state("bedroom_thermostat")
    assert result["id"] == "bedroom_thermostat"
    assert "temperature" in result["state"]
    assert "humidity" in result["state"]


def test_get_device_state_unknown_raises(provider: JsonProvider) -> None:
    with pytest.raises(ValueError, match="not found"):
        provider.get_device_state("no_such_device")


# ── set_device_state ─────────────────────────────────────────────────────────

def test_set_device_state_persists(provider: JsonProvider) -> None:
    provider.set_device_state("living_room_floor_lamp", {"on": True, "brightness": 99})
    result = provider.get_device_state("living_room_floor_lamp")
    assert result["state"]["brightness"] == 99
    assert result["state"]["on"] is True


def test_set_device_state_appends_history(provider: JsonProvider) -> None:
    provider.set_device_state("bathroom_light", {"on": True})
    history = provider.get_device_history("bathroom_light", hours=1)
    assert any(e["state"].get("on") is True for e in history)


# ── get_device_history ───────────────────────────────────────────────────────

def test_get_device_history_thermostat_has_entries(provider: JsonProvider) -> None:
    history = provider.get_device_history("bedroom_thermostat", hours=2)
    assert len(history) > 0
    assert all("timestamp" in e and "temperature" in e["state"] for e in history)


def test_get_device_history_sorted_ascending(provider: JsonProvider) -> None:
    history = provider.get_device_history("office_thermostat", hours=4)
    timestamps = [e["timestamp"] for e in history]
    assert timestamps == sorted(timestamps)


# ── automations ──────────────────────────────────────────────────────────────

def test_create_and_list_automation(provider: JsonProvider) -> None:
    auto = provider.create_automation(
        name="Morning lights",
        trigger={"type": "time", "time": "07:00"},
        action={"device_id": "bedroom_ceiling_light", "state": {"on": True}},
    )
    assert auto["name"] == "Morning lights"
    assert "id" in auto
    all_autos = provider.list_automations()
    assert any(a["id"] == auto["id"] for a in all_autos)


def test_delete_automation_returns_true(provider: JsonProvider) -> None:
    auto = provider.create_automation(
        name="Temp",
        trigger={"type": "time", "time": "22:00"},
        action={"device_id": "living_room_ceiling_light", "state": {"on": False}},
    )
    assert provider.delete_automation(auto["id"]) is True
    assert not any(a["id"] == auto["id"] for a in provider.list_automations())


def test_delete_automation_not_found_returns_false(provider: JsonProvider) -> None:
    assert provider.delete_automation("nonexistent_id") is False


# ── summarize_state ───────────────────────────────────────────────────────────

def test_summarize_whole_home(provider: JsonProvider) -> None:
    summary = provider.summarize_state()
    assert summary["area"] == "whole_home"
    assert summary["total_devices"] == 17
    assert "lights" in summary
    assert isinstance(summary["power_draw_watts"], float | int)
    assert "motion_detected_in" in summary


def test_summarize_by_area(provider: JsonProvider) -> None:
    summary = provider.summarize_state(area="office")
    assert summary["area"] == "office"
    assert summary["total_devices"] == 4
    assert summary["average_temperature"] is not None
