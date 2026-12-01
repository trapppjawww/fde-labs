"""Starter rate limiter: allows every request. Cap the demo so one client cannot run it unbounded."""

from __future__ import annotations


class RateLimiter:
    def __init__(self, limit: int = 8, window_s: float = 10.0) -> None:
        self.limit = limit
        self.window_s = window_s

    def allow(self, key: str, now: float | None = None) -> bool:
        # TODO: sliding or fixed window per key; return False when the key is over the cap.
        return True
