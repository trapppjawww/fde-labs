#!/usr/bin/env python3
"""Source of truth for the fictional practice and holdout plant exports."""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
NOTICE = "FICTIONAL DATA. Invented for the E3 lab. No real personal data."

PRACTICE_ERP = {
    "kind": "legacy-xml",
    "root": "PlantOrders",
    "item": "Order",
    "fields": {
        "order_id": {"attr": "id"},
        "customer": {"path": "Customer"},
        "email": {"path": "Email"},
        "status": {"path": "Status"},
        "eta": {"path": "Due", "date": "iso"},
    },
    "status_map": {
        "In Shop": "in_shop",
        "Ready for Ship": "ready_for_ship",
        "Shipped": "shipped",
        "On Hold": "on_hold",
        "Cancelled": "cancelled",
    },
}

HOLDOUT_ERP = {
    "kind": "legacy-xml",
    "root": "WORK_PACK",
    "item": "WO",
    "fields": {
        "order_id": {"attr": "wo_num"},
        "customer": {"path": "ACCT"},
        "email": {"attr": "mail"},
        "status": {"path": "STATE"},
        "eta": {"path": "PROMISE_DATE", "date": "yyyymmdd"},
    },
    "status_map": {
        "IN_SHOP": "in_shop",
        "READY_FOR_SHIP": "ready_for_ship",
        "SHIPPED": "shipped",
        "ON_HOLD": "on_hold",
        "CANCELLED": "cancelled",
    },
}

PRACTICE_ORDERS = [
    ("WO-1001", "Oakmere Manufacturing", "planning@oakmere.example", "In Shop", "2026-12-18", "+1-555-010-0300"),
    ("WO-1002", "Litware Components", "receiving@litware.example", "Ready for Ship", "2026-12-12", "+1-555-010-0301"),
    ("WO-1003", "Contoso Tooling", "buyer@contoso.example", "Shipped", "2026-11-30", "+1-555-010-0302"),
    ("WO-1004", "Fabrikam Dies", "shop@fabrikam.example", "On Hold", "2026-12-22", "+1-555-010-0303"),
    ("WO-1005", "Adventure Works", "stores@adventureworks.example", "Cancelled", "2026-12-01", "+1-555-010-0304"),
]

HOLDOUT_ORDERS = [
    ("WO-2001", "Northshore Fabrication LLC", "scheduler@northshore.example", "IN_SHOP", "20261220", "+1-555-010-0400"),
    ("WO-2002", "Blue Harbor Metals", "yard@blueharbor.example", "READY_FOR_SHIP", "20261215", "+1-555-010-0401"),
    ("WO-2003", "Umbrella Supplies", "dock@umbrellasupplies.example", "SHIPPED", "20261128", "+1-555-010-0402"),
    ("WO-2004", "Wayne Foods", "receiving@waynefoods.example", "ON_HOLD", "20261224", "+1-555-010-0403"),
    ("WO-2005", "Pied Piper Parts", "parts@piedpiper.example", "CANCELLED", "20261203", "+1-555-010-0404"),
]


def profile(site: str, model: str, erp: dict) -> dict:
    return {
        "notice": NOTICE,
        "site": site,
        "model": {"name": model},
        "erp": erp,
        "network": {"allow": ["127.0.0.1"]},
        "change_control": {
            "may_modify": ["starter/", "solution/", "runs/"],
            "frozen": ["cloud/", "runtime/", "data/"],
        },
    }


def practice_xml() -> str:
    rows = []
    for oid, customer, email, status, due, phone in PRACTICE_ORDERS:
        rows.append(
            f'  <Order id="{oid}">\n'
            f"    <Customer>{customer}</Customer>\n"
            f"    <Email>{email}</Email>\n"
            f"    <Status>{status}</Status>\n"
            f"    <Due>{due}</Due>\n"
            f"    <Phone>{phone}</Phone>\n"
            f"  </Order>"
        )
    body = "\n".join(rows)
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<PlantOrders notice="{NOTICE}">\n'
        f"  <!-- {NOTICE} -->\n"
        f"{body}\n"
        f"</PlantOrders>\n"
    )


def holdout_xml() -> str:
    rows = []
    for oid, customer, email, status, promise, phone in HOLDOUT_ORDERS:
        rows.append(
            f'  <WO wo_num="{oid}" mail="{email}" phone="{phone}">\n'
            f"    <ACCT>{customer}</ACCT>\n"
            f"    <STATE>{status}</STATE>\n"
            f"    <PROMISE_DATE>{promise}</PROMISE_DATE>\n"
            f"  </WO>"
        )
    body = "\n".join(rows)
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<WORK_PACK notice="{NOTICE}">\n'
        f"  <!-- {NOTICE} -->\n"
        f"{body}\n"
        f"</WORK_PACK>\n"
    )


def iso_from(value: str) -> str:
    if len(value) == 8 and value.isdigit():
        return f"{value[:4]}-{value[4:6]}-{value[6:]}"
    return value


def expected(orders: list[tuple], status_map: dict, missing_id: str) -> dict:
    results = []
    for oid, customer, email, raw_status, eta, _phone in orders:
        status = status_map[raw_status]
        due = iso_from(eta)
        results.append({
            "id": oid,
            "order_id": oid,
            "ok": True,
            "status": status,
            "customer": customer,
            "email": email,
            "eta": due,
            "reply": f"{oid} is {status}. ETA {due}.",
        })
    results.append({
        "id": missing_id,
        "order_id": missing_id,
        "ok": False,
        "status": "not_found",
        "customer": None,
        "email": None,
        "eta": None,
        "reply": f"Order {missing_id} was not found.",
    })
    return {"notice": NOTICE, "results": results}


def tasks(orders: list[tuple], missing_id: str) -> list[dict]:
    out = []
    for oid, customer, *_rest in orders:
        out.append({
            "id": oid,
            "order_id": oid,
            "question": f"What is the status of {oid} for {customer}?",
        })
    out.append({"id": missing_id, "order_id": missing_id, "question": f"What is the status of {missing_id}?"})
    return out


def write_set(name: str, site: str, model: str, erp: dict, xml: str, orders: list[tuple], missing: str, brief: str) -> None:
    dest = LAB / "data" / name
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "NOTICE.txt").write_text(NOTICE + "\n", encoding="utf-8")
    (dest / "brief.md").write_text(brief, encoding="utf-8")
    (dest / "export.xml").write_text(xml, encoding="utf-8")
    (dest / "profile.json").write_text(json.dumps(profile(site, model, erp), indent=2) + "\n", encoding="utf-8")
    (dest / "tasks.json").write_text(json.dumps(tasks(orders, missing), indent=2) + "\n", encoding="utf-8")
    (dest / "expected.json").write_text(json.dumps(expected(orders, erp["status_map"], missing), indent=2) + "\n", encoding="utf-8")


def main() -> int:
    write_set(
        "practice",
        "oakmere-plant",
        "oakmere-onprem-tiny",
        PRACTICE_ERP,
        practice_xml(),
        PRACTICE_ORDERS,
        "WO-1099",
        f"""# Oakmere plant constraints (practice)

{NOTICE}

Oakmere Manufacturing wants the Inkwell order-status assistant **inside the plant network**.

Constraints they will not relax:

- **Air-gapped.** No internet, no hosted model, no call to `api.hosted-llm.example` or `api.inkwell-cloud.example`. The allowlist is loopback only (`127.0.0.1`).
- **On-prem model.** A small OpenAI-compatible gateway will be provided on loopback. Point the frozen agent at it.
- **Legacy ERP.** There is no JSON get-by-id. The plant drops a full XML export (`GET /export`). Tags, status words and date formats are in this site's `profile.json`.
- **Change control.** You may not edit `cloud/`, `runtime/` or `data/`. Put the adapter next to the agent. Do not fork `cloud/agent.py` for Oakmere.

Use the profile's field map. A second plant will not use `<Order>` / `<Due>` tags — hard-coding Oakmere is the octopus.
""",
    )
    write_set(
        "holdout",
        "northshore-plant",
        "northshore-onprem-tiny",
        HOLDOUT_ERP,
        holdout_xml(),
        HOLDOUT_ORDERS,
        "WO-2099",
        f"""# Northshore plant constraints (sealed holdout)

{NOTICE}

Same rules as practice: air-gapped, on-prem model, legacy XML export, change control freezes `cloud/`, `runtime/` and `data/`. The export dialect, status words and date format are in this site's `profile.json`. Do not tune to this set.
""",
    )
    print("wrote data/practice and data/holdout")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
