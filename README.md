# Smart Home MCP Server

> **Demo GIF** — run `uvx mcp dev main.py` and record a session with the MCP Inspector, then drop the GIF here.

An [MCP](https://modelcontextprotocol.io) server that exposes a simulated smart home as Claude-callable tools. Designed so the **same interface drives a real [Home Assistant](https://www.home-assistant.io/) install** — swap one line at server startup.

---

## Architecture

```
Claude (MCP client)
        │  stdio · JSON-RPC 2.0
        ▼
┌───────────────────────┐
│   FastMCP server      │  main.py — 8 @mcp.tool() functions
└──────────┬────────────┘
           │ delegates every call
           ▼
┌──────────────────────────────────────┐
│        DeviceProvider  (ABC)         │  smart_home/providers/base.py
└────────────┬─────────────────────────┘
             │
     ┌───────┴────────┐
     ▼                ▼
JsonProvider    HomeAssistantProvider
(full impl.)    (stub — see comments for
     │           exact HA REST endpoints)
     ├── JsonStore ──► data/state.json
     └── simulation.py
          sine-wave temp drift
          schedule-based motion
          ±10 % power fluctuation
```

## Tools

| Tool | Description |
|---|---|
| `list_devices` | List / filter devices by area or type |
| `get_device_state` | Read live simulated state |
| `set_device_state` | Write state and persist |
| `get_device_history` | Time-series data (15-min synthetic intervals for sensors) |
| `list_automations` | Read all automations |
| `create_automation` | Create automation with trigger + action + optional condition |
| `delete_automation` | Delete by ID |
| `summarize_state` | Pre-computed summary — power draw, temps, motion, lights |

## Quick Start

```bash
git clone <repo-url>
cd smart-home-mcp

# install deps + run
uv run python main.py
```

Inspect tools interactively with the MCP Inspector:

```bash
uvx mcp dev main.py
```

Connect to **Claude Desktop** — add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "smart-home": {
      "command": "uv",
      "args": ["run", "python", "main.py"],
      "cwd": "/absolute/path/to/smart-home-mcp"
    }
  }
}
```

Connect to **Claude Code** — add to `.claude/settings.json` in the project:

```json
{
  "mcpServers": {
    "smart-home": {
      "command": "uv",
      "args": ["run", "python", "main.py"]
    }
  }
}
```

## Example Interactions

**"What's the energy situation at home right now?"**
> Claude calls `summarize_state()` → reports total power draw, which rooms have devices on, current temperatures.

**"Turn off everything in the office for the night."**
> Claude calls `list_devices(area="office")` → iterates results → calls `set_device_state(...)` for each active device.

**"Set up a morning routine that turns the bedroom light on at 7 am."**
> Claude calls `create_automation` with a time trigger and a light action — full agentic write operation, persisted to `state.json`.

## Extending with a Real Provider

1. Open [`smart_home/providers/ha_provider.py`](smart_home/providers/ha_provider.py) — every `raise NotImplementedError` includes a comment with the exact Home Assistant REST endpoint.

2. Change **one line** in `main.py`:

```python
# Before
provider = JsonProvider()

# After
import os
from smart_home.providers.ha_provider import HomeAssistantProvider
provider = HomeAssistantProvider(
    base_url="http://homeassistant.local:8123",
    token=os.environ["HA_TOKEN"],
)
```

3. All eight tools, their schemas, and the tests are unchanged.

## Running Tests

```bash
uv run --group dev pytest -v
```

## What This Demonstrates

- **MCP server development** — stdio transport, tool registration, schema derivation from Python type hints and docstrings
- **Provider abstraction** — `DeviceProvider` ABC decouples tools from backend; real hardware is a one-line swap
- **Agentic write operations** — `create_automation` is a multi-step, structured write driven entirely by Claude
- **On-demand simulation** — sine-wave temperature drift + seeded noise, schedule-based motion, no background threads
- **Pydantic v2 data modelling** — `Device`, `HistoryEntry`, `Automation` with runtime validation and JSON serialisation
- **Python project hygiene** — `pyproject.toml`, `uv`, full type hints, `pytest` test suite
