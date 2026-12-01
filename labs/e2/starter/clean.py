"""The starter does not normalize, dedupe, or look at the other sources."""

from __future__ import annotations


def clean(extracted: dict) -> dict:
    customers = []
    for i, row in enumerate(extracted.get("crm") or [], start=1):
        email = row.get("Email") or row.get("email") or ""
        name = row.get("Name") or row.get("Account Name") or row.get("name") or ""
        customers.append(
            {
                "customer_id": f"CUS-{i:03d}",
                "name": name,
                "email": email,
                "phone": row.get("Phone") or row.get("phone") or "",
            }
        )
    return {"customers": customers, "orders": [], "invoices": []}
