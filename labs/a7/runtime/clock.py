"""Deterministic lab clock. 1 lab-ms per lab token on a call. Parallel batches use max, not sum.

These are lab-ms, not hosted-API latency and not wall time measured on the box.
"""

from __future__ import annotations


def lab_ms_for_tokens(tokens: int) -> int:
    return max(1, int(tokens))


class Clock:
    def __init__(self) -> None:
        self.ms = 0

    def serial(self, tokens: int) -> int:
        cost = lab_ms_for_tokens(tokens)
        self.ms += cost
        return cost

    def parallel(self, token_counts: list[int]) -> int:
        cost = max((lab_ms_for_tokens(t) for t in token_counts), default=0)
        self.ms += cost
        return cost
