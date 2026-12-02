"""Audit helpers. The starter accepts incomplete events and short retention."""

from __future__ import annotations

REQUIRED_FIELDS = ("actor", "action", "resource", "ts", "request_id")

RETENTION_FLOOR = {
    "finance": 2555,
    "healthcare": 2190,
    "public": 1095,
}


def audit_event_complete(event: dict) -> bool:
    # TODO: every required field must be present and non-empty.
    return True


def profile_schema_complete(profile: dict) -> bool:
    return True


def retention_meets(profile: dict, sector: str | None = None) -> bool:
    # TODO: compare audit.retention_days to RETENTION_FLOOR for the sector.
    return True


def logs_leave_region(profile: dict) -> bool:
    return False
