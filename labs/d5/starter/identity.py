"""SSO and service-account helpers. The starter trusts every account."""

from __future__ import annotations


def sso_ready(profile: dict) -> bool:
    # TODO: return True only when OIDC SSO is configured with the customer's IdP.
    return True


def scim_status(profile: dict) -> str:
    # TODO: return "live", "roadmap" or "absent" from the profile. The starter pretends SCIM is live.
    return "live"


def service_account_ok(account: dict) -> bool:
    # TODO: require a svc- name, no human login, not shared, vaulted, rotation_days <= 90, exactly one workload.
    return True
