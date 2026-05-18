from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from .models import StoreSchema

logger = logging.getLogger(__name__)

_DEFAULT_PATH = Path(os.environ.get("SMART_HOME_STATE_FILE", "data/state.json"))
HISTORY_CAP = 500


class JsonStore:
    def __init__(self, path: Path = _DEFAULT_PATH):
        self.path = path

    def load(self) -> StoreSchema:
        with open(self.path) as f:
            return StoreSchema.model_validate(json.load(f))

    def save(self, schema: StoreSchema) -> None:
        if len(schema.history) > HISTORY_CAP:
            schema.history = schema.history[-HISTORY_CAP:]
        with open(self.path, "w") as f:
            json.dump(schema.model_dump(mode="json"), f, indent=2)
        logger.debug("saved state to %s", self.path)
