"""Starter gate: always ships. That is the bug."""

from __future__ import annotations


def decide(result: dict, baseline: dict) -> dict:
    # TODO: block when n < min_samples, or when pass_rate falls more than max_drop
    # below the baseline. Do not ship a regression just because a test happened to run.
    return {"block": False, "reason": "starter always ships"}
