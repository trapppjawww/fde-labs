"""Starter release manager: ships 100% to the new version and never rolls back."""

from __future__ import annotations

from pathlib import Path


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
        # TODO: send canary_percent of ids to the canary, deterministically. If there is no
        # canary (or you have rolled back), everyone gets stable.
        return "canary" if self.canary else "stable"

    def record(self, lane: str, ok: bool) -> None:
        # TODO: count ok/err per lane. If the canary has at least min_samples and
        # err/total >= error_threshold, call rollback().
        bucket = self.stats.setdefault(lane, {"ok": 0, "err": 0})
        bucket["ok" if ok else "err"] += 1

    def rollback(self) -> None:
        # TODO: drop the canary, set percent to 0, remember that you rolled back.
        return None

    def health(self) -> dict:
        return {"status": "ok", "stable": self.stable, "canary": self.canary, "rolled_back": self.rolled_back}

    def snapshot(self, path: Path | None = None) -> dict:
        data = {
            "stable": self.stable,
            "canary": self.canary,
            "canary_percent": self.canary_percent,
            "rolled_back": self.rolled_back,
            "stats": self.stats,
        }
        if path:
            path.write_text(__import__("json").dumps(data, indent=2), encoding="utf-8")
        return data
