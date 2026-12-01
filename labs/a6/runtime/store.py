"""Durable snapshot: execution checkpoint, business state, and the effect outbox together."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any


class Store:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else None
        self._snap: dict[str, Any] | None = None
        if self.path and self.path.is_file():
            self._snap = json.loads(self.path.read_text(encoding="utf-8"))

    def load(self) -> dict[str, Any] | None:
        return copy.deepcopy(self._snap) if self._snap is not None else None

    def save(self, snapshot: dict[str, Any] | None) -> None:
        self._snap = copy.deepcopy(snapshot)
        if self.path is not None and snapshot is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(self.path.suffix + ".tmp")
            tmp.write_text(json.dumps(self._snap, indent=2), encoding="utf-8")
            tmp.replace(self.path)
