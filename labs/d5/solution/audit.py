"""Audit completeness and industry retention floors."""

from __future__ import annotations

REQUIRED_FIELDS = ("actor", "action", "resource", "ts", "request_id")

# Floors used in this lab (days). They are teaching defaults, not legal advice.
RETENTION_FLOOR = {
    "finance": 2555,      # seven years
    "healthcare": 2190,   # six years
    "public": 1095,       # three years
}


def audit_event_complete(event: dict) -> bool:
    for field in REQUIRED_FIELDS:
        value = event.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            return False
    return True


def profile_schema_complete(profile: dict) -> bool:
    fields = set((profile.get("audit") or {}).get("fields") or [])
    return set(REQUIRED_FIELDS).issubset(fields)


def retention_meets(profile: dict, sector: str | None = None) -> bool:
    industry = sector or (profile.get("customer") or {}).get("sector") or ""
    floor = RETENTION_FLOOR.get(industry, 365)
    try:
        days = int((profile.get("audit") or {}).get("retention_days"))
    except (TypeError, ValueError):
        return False
    return days >= floor


def logs_leave_region(profile: dict) -> bool:
    log_region = (profile.get("audit") or {}).get("region")
    allowed = set((profile.get("residency") or {}).get("allowed_regions") or [])
    return bool(log_region) and log_region not in allowed
