"""Sliding-window rate limiter. Used to cap a public demo (L.10)."""

from __future__ import annotations

import time
from collections import defaultdict


class RateLimiter:
    def __init__(self, limit: int = 8, window_s: float = 10.0) -> None:
        self.limit = limit
        self.window_s = window_s
        self._hits: dict[str, list[float]] = defaultdict(list)

    def allow(self, key: str, now: float | None = None) -> bool:
        t = time.monotonic() if now is None else now
        cutoff = t - self.window_s
        q = [h for h in self._hits[key] if h > cutoff]
        if len(q) >= self.limit:
            self._hits[key] = q
            return False
        q.append(t)
        self._hits[key] = q
        return True
