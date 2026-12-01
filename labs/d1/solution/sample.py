"""Keep every error and every slow trace; sample the rest at `rate`.

In production you cannot review 100% of traces. Tail-based sampling (keep the
interesting ones) plus a low head rate on the rest is the usual compromise.
`rng` is injected so tests are deterministic.
"""

from __future__ import annotations

import random


def should_keep(trace: dict, *, rate: float = 0.1, always_errors: bool = True,
                slow_ms: float = 2000.0, rng: random.Random | None = None) -> bool:
    rng = rng or random.Random()
    spans = trace.get("spans") or []
    if always_errors and any(s.get("status") == "ERROR" for s in spans):
        return True
    # The root is the span with no parent; fall back to the longest span.
    root = next((s for s in spans if not s.get("parent_span_id")), None)
    dur = (root or max(spans, key=lambda s: s.get("duration_ms", 0), default={})).get("duration_ms", 0) or 0
    if slow_ms is not None and dur >= slow_ms:
        return True
    if rate <= 0:
        return False
    if rate >= 1:
        return True
    return rng.random() < rate
