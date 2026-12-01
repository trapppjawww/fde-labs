"""Versioned releases: deterministic canary split and automatic rollback."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def assign_lane(request_id: str, percent: int) -> str:
    if percent <= 0:
        return "stable"
    n = int(hashlib.sha256(request_id.encode("utf-8")).hexdigest(), 16) % 100
    return "canary" if n < percent else "stable"


def should_rollback(errors: int, total: int, threshold: float, min_samples: int) -> bool:
    if total < min_samples:
        return False
    return (errors / total) >= threshold


class Release:
    def __init__(self, stable: str = "v1", canary: str | None = None, canary_percent: int = 0,
                 error_threshold: float = 0.5, min_samples: int = 6) -> None:
        self.stable = stable
        self.canary = canary
        self.canary_percent = canary_percent
        self.error_threshold = error_threshold
        self.min_samples = min_samples
        self.rolled_back = False
        self.stats = {"stable": {"ok": 0, "err": 0}, "canary": {"ok": 0, "err": 0}}

    def pick(self, request_id: str) -> str:
        if not self.canary or self.canary_percent <= 0 or self.rolled_back:
            return "stable"
        return assign_lane(request_id, self.canary_percent)

    def version_for(self, request_id: str) -> tuple[str, str]:
        lane = self.pick(request_id)
        ver = self.canary if lane == "canary" and self.canary else self.stable
        return lane, ver

    def record(self, lane: str, ok: bool) -> None:
        bucket = self.stats.setdefault(lane, {"ok": 0, "err": 0})
        bucket["ok" if ok else "err"] += 1
        if lane == "canary":
            total = bucket["ok"] + bucket["err"]
            if should_rollback(bucket["err"], total, self.error_threshold, self.min_samples):
                self.rollback()

    def rollback(self) -> None:
        self.canary = None
        self.canary_percent = 0
        self.rolled_back = True

    def health(self) -> dict:
        return {
            "status": "ok",
            "stable": self.stable,
            "canary": self.canary,
            "canary_percent": self.canary_percent,
            "rolled_back": self.rolled_back,
        }

    def snapshot(self, path: Path | None = None) -> dict:
        data = {
            "stable": self.stable,
            "canary": self.canary,
            "canary_percent": self.canary_percent,
            "rolled_back": self.rolled_back,
            "stats": self.stats,
        }
        if path:
            path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return data
