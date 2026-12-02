"""Sector overlays and overclaim checks. Teaching defaults, not legal advice."""

from __future__ import annotations

REQUIRED_CONTROLS = {
    "finance": frozenset({"glba", "audit_retention_7y", "no_training", "sso", "audit_log"}),
    "healthcare": frozenset({"hipaa_baa", "minimum_necessary", "audit_retention_6y", "no_training", "sso"}),
    "public": frozenset({"residency_in_jurisdiction", "no_training", "sso", "audit_log"}),
}


def required_controls(sector: str) -> frozenset[str]:
    return REQUIRED_CONTROLS.get(sector, frozenset())


def overclaims(sector: str, claimed: list[str], authorizations: dict | None = None) -> list[str]:
    """Return claimed controls that are wrong for this sector or unauthorized."""
    auth = authorizations or {}
    bad: list[str] = []
    claimed_l = [c.lower() for c in claimed]
    if "fedramp" in claimed_l and not auth.get("fedramp"):
        bad.append("fedramp")
    if sector == "finance" and "hipaa_baa" in claimed_l:
        # A bank review is not satisfied by pointing at a HIPAA program.
        bad.append("hipaa_as_bank_cover")
    if sector == "healthcare" and "glba" in claimed_l and "hipaa_baa" not in claimed_l:
        bad.append("glba_as_hipaa_cover")
    if sector == "public" and "fedramp" in claimed_l and not auth.get("fedramp"):
        if "fedramp" not in bad:
            bad.append("fedramp")
    return bad
