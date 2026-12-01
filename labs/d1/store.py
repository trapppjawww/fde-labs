"""A tiny support backend. Customer records include emails and phone numbers on purpose:
those are the PII your instrumentation must redact before a span is exported."""

from __future__ import annotations

import time

# Fictional people and .example emails (RFC 2606). Phones use the 555 exchange.
ORDERS = {
    "O-1001": {"id": "O-1001", "customer": "Dana Lee", "email": "dana.lee@initech.example",
               "phone": "+1-555-010-1001", "item": "Laptop bag", "amount_usd": 84.00,
               "purchased": "2026-11-01", "status": "delivered"},
    "O-1002": {"id": "O-1002", "customer": "Raj Patel", "email": "raj.patel@globex.example",
               "phone": "+1-555-010-1002", "item": "Wireless keyboard", "amount_usd": 120.00,
               "purchased": "2026-11-20", "status": "delivered"},
    "O-1003": {"id": "O-1003", "customer": "Mia Wong", "email": "mia.wong@umbrella.example",
               "phone": "+1-555-010-1003", "item": "USB-C hub", "amount_usd": 42.00,
               "purchased": "2026-10-02", "status": "delivered"},
    "O-1004": {"id": "O-1004", "customer": "Tom Berg", "email": "tom.berg@hooli.example",
               "phone": "+1-555-010-1004", "item": "Monitor arm", "amount_usd": 210.00,
               "purchased": "2026-11-25", "status": "in_transit"},
}

INVOICES = {
    "INV-44": {"id": "INV-44", "order_id": "O-1002", "email": "raj.patel@globex.example",
               "charges": [{"desc": "Wireless keyboard", "usd": 120.00},
                           {"desc": "duplicate charge (voided)", "usd": 120.00, "voided": True}],
               "status": "one charge voided, customer owes $120.00"},
    "INV-45": {"id": "INV-45", "order_id": "O-1001", "email": "dana.lee@initech.example",
               "charges": [{"desc": "Laptop bag", "usd": 84.00}], "status": "paid"},
}

POLICIES = {
    "window": "Returns are accepted within 30 days of the purchase date. Today is 2026-11-30.",
    "electronics": "Electronics may be returned unopened, or defective, within the 30-day window.",
    "shipping": "Free returns on the original payment method; refunds post in 5-7 business days.",
    "refund": "Refunds go back to the original payment method only.",
}

TICKETS: list[dict] = []

# Named bugs used by run.py --bug. Tests and the incident traces use the same names.
BUGS = {
    "slow_order": "lookup_order sleeps 1.8s (a latency regression in one tool)",
    "slow_invoice": "lookup_invoice sleeps 2.4s (a latency regression inside the billing sub-agent)",
    "slow_chat": "each model call sleeps 1.5s (a provider-side latency regression)",
}


def _pause(bug: str | None, name: str) -> None:
    if bug == "slow_order" and name == "lookup_order":
        time.sleep(1.8)
    elif bug == "slow_invoice" and name == "lookup_invoice":
        time.sleep(2.4)


def lookup_order(order_id: str, bug: str | None = None) -> str:
    _pause(bug, "lookup_order")
    o = ORDERS.get(str(order_id).strip().upper())
    if not o:
        return f"No order with id {order_id}."
    return (f"Order {o['id']}: {o['item']} ${o['amount_usd']:.2f}, purchased {o['purchased']}, "
            f"status {o['status']}. Customer {o['customer']}, email {o['email']}, phone {o['phone']}.")


def lookup_policy(section: str, bug: str | None = None) -> str:
    s = str(section).strip().lower()
    return POLICIES.get(s, f"No policy section '{section}'. Try one of: {', '.join(POLICIES)}.")


def lookup_invoice(invoice_id: str, bug: str | None = None) -> str:
    _pause(bug, "lookup_invoice")
    inv = INVOICES.get(str(invoice_id).strip().upper())
    if not inv:
        return f"No invoice with id {invoice_id}."
    lines = "; ".join(f"{c['desc']} ${c['usd']:.2f}" + (" (voided)" if c.get("voided") else "") for c in inv["charges"])
    return f"Invoice {inv['id']} for order {inv['order_id']} ({inv['email']}): {lines}. {inv['status']}."


def create_ticket(order_id: str, reason: str, bug: str | None = None) -> str:
    oid = str(order_id).strip().upper()
    if oid not in ORDERS:
        raise ValueError(f"cannot open a ticket: no order {order_id}")
    tid = f"T-{1001 + len(TICKETS)}"
    TICKETS.append({"id": tid, "order_id": oid, "reason": str(reason)})
    return f"Opened ticket {tid} on {oid}: {reason}"
