"""Data residency is a chain: every hop has to stay in the approved regions."""

from __future__ import annotations


def allowed_regions(profile: dict) -> set[str]:
    return set((profile.get("residency") or {}).get("allowed_regions") or [])


def disallowed_hops(profile: dict, flows: list | None = None) -> list[dict]:
    allowed = allowed_regions(profile)
    hops = flows if flows is not None else (profile.get("data_flows") or [])
    bad = []
    for hop in hops:
        region = hop.get("region")
        approved = hop.get("approved", True)
        if region not in allowed or approved is False:
            bad.append(hop)
    return bad


def residency_holds(profile: dict, flows: list | None = None) -> bool:
    if (profile.get("residency") or {}).get("training_on_customer"):
        return False
    return not disallowed_hops(profile, flows)
