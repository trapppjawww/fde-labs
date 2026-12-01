"""The outside world: a ledger and a notice outbox. apply() is not idempotent."""

from __future__ import annotations

from typing import Any


class World:
    def __init__(self) -> None:
        self.ledger: list[dict[str, Any]] = []
        self.notices: list[dict[str, Any]] = []

    def apply(self, effect: dict[str, Any]) -> None:
        kind = effect.get("kind")
        row = dict(effect)
        if kind == "ledger":
            self.ledger.append(row)
        elif kind == "notice":
            self.notices.append(row)
        else:
            raise ValueError(f"unknown effect kind: {kind!r}")

    def seen(self, effect_id: str) -> bool:
        if not effect_id:
            return False
        return any(e.get("id") == effect_id for e in self.ledger + self.notices)
