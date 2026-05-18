from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class DeviceProvider(ABC):
    """Abstract interface for smart-home backends.

    Implement this class to target a different backend (e.g. Home Assistant).
    All eight MCP tools delegate to one method each — swap the provider at
    server startup and no tool code changes.
    """

    @abstractmethod
    def list_devices(self, area: str | None = None, type: str | None = None) -> list[dict[str, Any]]:
        """Return all devices, optionally filtered by area or type."""
        ...

    @abstractmethod
    def get_device_state(self, device_id: str) -> dict[str, Any]:
        """Return the live state of a single device."""
        ...

    @abstractmethod
    def set_device_state(self, device_id: str, state: dict[str, Any]) -> dict[str, Any]:
        """Merge state into a device and persist. Returns the updated full state."""
        ...

    @abstractmethod
    def get_device_history(self, device_id: str, hours: int) -> list[dict[str, Any]]:
        """Return time-series state entries for the last N hours."""
        ...

    @abstractmethod
    def list_automations(self) -> list[dict[str, Any]]:
        """Return all registered automations."""
        ...

    @abstractmethod
    def create_automation(
        self,
        name: str,
        trigger: dict[str, Any],
        action: dict[str, Any],
        condition: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create, persist, and return a new automation."""
        ...

    @abstractmethod
    def delete_automation(self, automation_id: str) -> bool:
        """Delete an automation by ID. Returns True if found and removed."""
        ...

    @abstractmethod
    def summarize_state(self, area: str | None = None) -> dict[str, Any]:
        """Return a pre-computed summary of home state (lights, power, temps, motion)."""
        ...
