from __future__ import annotations

import math
import random
from datetime import datetime, timedelta
from typing import Any


def breathe(
    device_type: str,
    device_id: str,
    state: dict[str, Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return a simulated live state for the given moment.

    Temperature drifts on a sine wave (±1.5 °C, coolest 4 am, warmest 4 pm) plus
    small seeded noise so repeated calls within the same hour are stable.
    Motion probability follows a daily schedule.
    Smart-plug power fluctuates ±10 %.
    """
    now = now or datetime.now()
    result = dict(state)
    hour = now.hour + now.minute / 60

    if device_type == "thermostat":
        rng = random.Random(hash(device_id) ^ now.hour ^ now.day)
        drift = 1.5 * math.sin(2 * math.pi * (hour - 4) / 24)
        result["temperature"] = round(state["temperature"] + drift + rng.uniform(-0.2, 0.2), 1)
        humid_drift = 3.0 * math.sin(2 * math.pi * (hour - 6) / 24)
        result["humidity"] = round(
            max(20.0, min(90.0, state["humidity"] + humid_drift + rng.uniform(-0.5, 0.5))), 1
        )

    elif device_type == "smart_plug" and state.get("on"):
        rng = random.Random(hash(device_id) ^ int(now.timestamp() / 60))
        result["power_draw_watts"] = round(state["power_draw_watts"] * rng.uniform(0.9, 1.1), 1)

    elif device_type == "motion_sensor":
        active_hours = {7, 8, 12, 13, 18, 19, 20, 21}
        prob = 0.30 if now.hour in active_hours else 0.05
        rng = random.Random(hash(device_id) ^ now.hour ^ (now.minute // 5) ^ now.day)
        if rng.random() < prob:
            result["motion_detected"] = True
            result["last_triggered"] = now.isoformat(timespec="seconds")
        else:
            result["motion_detected"] = False

    return result


# Device types that produce meaningful synthetic history
_SYNTHETIC_TYPES = {"thermostat", "motion_sensor", "smart_plug"}


def generate_history(
    device_type: str,
    device_id: str,
    base_state: dict[str, Any],
    hours: int,
    now: datetime | None = None,
) -> list[dict[str, Any]]:
    """Generate synthetic historical readings at 15-minute intervals."""
    if device_type not in _SYNTHETIC_TYPES:
        return []
    now = now or datetime.now()
    entries: list[dict[str, Any]] = []
    total_points = (hours * 60) // 15
    for i in range(total_points, 0, -1):
        ts = now - timedelta(minutes=i * 15)
        entries.append({
            "timestamp": ts.isoformat(timespec="seconds"),
            "state": breathe(device_type, device_id, base_state, ts),
        })
    return entries
