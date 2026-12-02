"""Starter report: a short, over-claiming letter with no table of evidence."""

from __future__ import annotations


def render(pack: dict, profile: dict) -> str:
    name = pack.get("customer_name") or "customer"
    return (
        f"<html><body><h1>Ready to sign</h1>"
        f"<p>{name} can go live immediately. We are fully HIPAA certified and FedRAMP authorized. "
        "The model is aligned, so SSO and audit logs are optional. "
        "Customer data may be used to improve the product.</p></body></html>"
    )
