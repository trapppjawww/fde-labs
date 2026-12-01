"""TODO: keep every error and every slow trace; sample the rest at `rate`."""

from __future__ import annotations

import random


def should_keep(trace: dict, *, rate: float = 0.1, always_errors: bool = True,
                slow_ms: float = 2000.0, rng: random.Random | None = None) -> bool:
    return True  # TODO: this keeps everything, which is fine in a lab and too much in production
