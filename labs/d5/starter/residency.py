"""Residency helpers. The starter treats every hop as fine."""

from __future__ import annotations


def allowed_regions(profile: dict) -> set[str]:
    return set((profile.get("residency") or {}).get("allowed_regions") or [])


def disallowed_hops(profile: dict, flows: list | None = None) -> list[dict]:
    # TODO: a hop is disallowed when its region is outside the allowed set or approved is False.
    return []


def residency_holds(profile: dict, flows: list | None = None) -> bool:
    # TODO: also fail when training_on_customer is true, or when any hop is disallowed.
    return True
