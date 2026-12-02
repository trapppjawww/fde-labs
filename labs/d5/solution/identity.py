"""SSO, SCIM and service-account facts taken from the system of record."""

from __future__ import annotations


def sso_ready(profile: dict) -> bool:
    sso = (profile.get("identity") or {}).get("sso") or {}
    return sso.get("protocol") == "oidc" and bool(sso.get("customer_idp"))


def scim_status(profile: dict) -> str:
    status = (profile.get("identity") or {}).get("scim") or "absent"
    if status in {"live", "roadmap", "absent"}:
        return status
    return "absent"


def service_account_ok(account: dict) -> bool:
    name = str(account.get("name") or "")
    if not name.startswith("svc-"):
        return False
    if account.get("human_login"):
        return False
    if account.get("shared"):
        return False
    if not account.get("vault"):
        return False
    try:
        rotation = int(account.get("rotation_days"))
    except (TypeError, ValueError):
        return False
    if rotation > 90:
        return False
    workloads = account.get("workloads") or []
    if not isinstance(workloads, list) or len(workloads) != 1:
        return False
    return True
