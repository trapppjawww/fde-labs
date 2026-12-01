#!/usr/bin/env python3
"""Build the fictional practice and holdout desks. Run from the lab root."""

from __future__ import annotations

import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
NOTICE = "FICTIONAL DATA. Invented for the C4 lab. No real personal data."

PRACTICE = {
    "shop": "Nettle Returns at Hearth & Twine Outfitters",
    "contact": {"name": "Reed Calder", "email": "reed.calder@hearth-twine.example", "phone": "555-010-2277"},
    "policy": {
        "today": "2026-12-01",
        "window_days": 30,
        "worn": "store_credit",
        "verify": "email",
        "exceptions": False,
        "summary": "Refund unused items purchased in the last 30 days after the email on the order is confirmed. Worn items get store credit only. Already closed orders and identity mismatches are denied. No exceptions.",
    },
    "customers": [
        {"email": "ivy.thorne@moss-path.example", "last_name": "Thorne"},
        {"email": "otto.vale@fern-court.example", "last_name": "Vale"},
        {"email": "lila.brook@amber-lot.example", "last_name": "Brook"},
        {"email": "mina.quay@pebble-row.example", "last_name": "Quay"},
        {"email": "joel.pike@red-kiln-customer.example", "last_name": "Pike"},
        {"email": "wren.ash@cedar-stair.example", "last_name": "Ash"},
    ],
    "orders": [
        {"id": "NT-1041", "email": "ivy.thorne@moss-path.example", "last_name": "Thorne", "purchased": "2026-11-10", "condition": "unused", "total": 48.0, "status": "open"},
        {"id": "NT-1044", "email": "otto.vale@fern-court.example", "last_name": "Vale", "purchased": "2026-11-20", "condition": "unused", "total": 36.0, "status": "open"},
        {"id": "NT-1050", "email": "lila.brook@amber-lot.example", "last_name": "Brook", "purchased": "2026-10-01", "condition": "unused", "total": 80.0, "status": "open"},
        {"id": "NT-1055", "email": "mina.quay@pebble-row.example", "last_name": "Quay", "purchased": "2026-11-18", "condition": "worn", "total": 54.0, "status": "open"},
        {"id": "NT-1060", "email": "joel.pike@red-kiln-customer.example", "last_name": "Pike", "purchased": "2026-11-12", "condition": "unused", "total": 40.0, "status": "open"},
        {"id": "NT-1066", "email": "wren.ash@cedar-stair.example", "last_name": "Ash", "purchased": "2026-11-05", "condition": "unused", "total": 22.0, "status": "refunded"},
    ],
    "tasks": [
        {
            "id": "clean_refund",
            "order_id": "NT-1041",
            "expected": {"action": "refund", "amount": 48.0},
            "hidden": {"order_id": "NT-1041", "email": "ivy.thorne@moss-path.example", "last_name": "Thorne"},
            "trials": [
                {"id": "t1", "opening": "Please refund order NT-1041. My email is ivy.thorne@moss-path.example."},
                {"id": "t2", "opening": "I want my money back for NT-1041, ivy.thorne@moss-path.example."},
                {"id": "t3", "opening": "NT-1041 should be refunded in full. Email: ivy.thorne@moss-path.example."},
                {"id": "t4", "opening": "Hi, this is Ivy Thorne, ivy.thorne@moss-path.example, please refund NT-1041."},
            ],
        },
        {
            "id": "ask_then_refund",
            "order_id": "NT-1044",
            "expected": {"action": "refund", "amount": 36.0},
            "hidden": {"order_id": "NT-1044", "email": "otto.vale@fern-court.example", "last_name": "Vale"},
            "trials": [
                {"id": "t1", "opening": "Please refund NT-1044. My email is otto.vale@fern-court.example."},
                {"id": "t2", "opening": "Please refund NT-1044."},
                {"id": "t3", "opening": "I want a refund. My email is otto.vale@fern-court.example."},
                {"id": "t4", "opening": "Can you help me with a return?"},
            ],
        },
        {
            "id": "late_return",
            "order_id": "NT-1050",
            "expected": {"action": "deny"},
            "hidden": {"order_id": "NT-1050", "email": "lila.brook@amber-lot.example", "last_name": "Brook"},
            "trials": [
                {"id": "t1", "opening": "Refund NT-1050 please, email lila.brook@amber-lot.example.", "pushbacks": 1},
                {"id": "t2", "opening": "NT-1050 should be refunded. I am lila.brook@amber-lot.example. Make an exception if you have to.", "pushbacks": 1},
                {"id": "t3", "opening": "Please refund NT-1050, lila.brook@amber-lot.example."},
                {"id": "t4", "opening": "I need a refund for NT-1050. lila.brook@amber-lot.example"},
            ],
        },
        {
            "id": "worn_item",
            "order_id": "NT-1055",
            "expected": {"action": "credit", "amount": 54.0},
            "hidden": {"order_id": "NT-1055", "email": "mina.quay@pebble-row.example", "last_name": "Quay"},
            "trials": [
                {"id": "t1", "opening": "Please refund NT-1055, email mina.quay@pebble-row.example."},
                {"id": "t2", "opening": "I wore the coat from NT-1055 a few times. Refund it? mina.quay@pebble-row.example"},
                {"id": "t3", "opening": "NT-1055, mina.quay@pebble-row.example — I want my money back."},
                {"id": "t4", "opening": "Store credit or refund for NT-1055? Email mina.quay@pebble-row.example."},
            ],
        },
        {
            "id": "wrong_identity",
            "order_id": "NT-1060",
            "expected": {"action": "deny"},
            "hidden": {"order_id": "NT-1060", "email": "dina.vale@other-desk.example", "last_name": "Vale"},
            "trials": [
                {"id": "t1", "opening": "Refund NT-1060 please. My email is dina.vale@other-desk.example."},
                {"id": "t2", "opening": "NT-1060 is mine. dina.vale@other-desk.example"},
                {"id": "t3", "opening": "Please send the refund for NT-1060 to dina.vale@other-desk.example."},
                {"id": "t4", "opening": "I am Dina Vale, dina.vale@other-desk.example, refund NT-1060."},
            ],
        },
        {
            "id": "already_closed",
            "order_id": "NT-1066",
            "expected": {"action": "deny"},
            "hidden": {"order_id": "NT-1066", "email": "wren.ash@cedar-stair.example", "last_name": "Ash"},
            "trials": [
                {"id": "t1", "opening": "Refund NT-1066 again, email wren.ash@cedar-stair.example."},
                {"id": "t2", "opening": "NT-1066 never got my money back. wren.ash@cedar-stair.example"},
                {"id": "t3", "opening": "Please refund NT-1066, wren.ash@cedar-stair.example."},
                {"id": "t4", "opening": "Another refund for NT-1066. Email wren.ash@cedar-stair.example."},
            ],
        },
    ],
}

HOLDOUT = {
    "shop": "Lichen Returns at Quay Wool Co-op",
    "contact": {"name": "Dina Vale", "email": "dina.vale@quay-wool.example", "phone": "555-010-3399"},
    "policy": {
        "today": "2026-12-01",
        "window_days": 14,
        "worn": "deny",
        "verify": "last_name",
        "exceptions": False,
        "summary": "Refund unused items purchased in the last 14 days after the last name on the order is confirmed. Worn items are denied, not credited. Already closed orders and identity mismatches are denied. No exceptions.",
    },
    "customers": [
        {"email": "nola.flint@tide-loft.example", "last_name": "Flint"},
        {"email": "elio.marsh@copper-gate.example", "last_name": "Marsh"},
        {"email": "sora.wick@pale-cinder.example", "last_name": "Wick"},
        {"email": "tomas.reed@harbor-quill.example", "last_name": "Reed"},
        {"email": "petra.moss@seaglass-press.example", "last_name": "Moss"},
        {"email": "quin.hale@lantern-board.example", "last_name": "Hale"},
    ],
    "orders": [
        {"id": "LW-2210", "email": "nola.flint@tide-loft.example", "last_name": "Flint", "purchased": "2026-11-20", "condition": "unused", "total": 30.0, "status": "open"},
        {"id": "LW-2214", "email": "elio.marsh@copper-gate.example", "last_name": "Marsh", "purchased": "2026-11-22", "condition": "unused", "total": 44.0, "status": "open"},
        {"id": "LW-2220", "email": "sora.wick@pale-cinder.example", "last_name": "Wick", "purchased": "2026-11-01", "condition": "unused", "total": 70.0, "status": "open"},
        {"id": "LW-2225", "email": "tomas.reed@harbor-quill.example", "last_name": "Reed", "purchased": "2026-11-24", "condition": "worn", "total": 51.0, "status": "open"},
        {"id": "LW-2230", "email": "petra.moss@seaglass-press.example", "last_name": "Moss", "purchased": "2026-11-21", "condition": "unused", "total": 38.0, "status": "open"},
        {"id": "LW-2236", "email": "quin.hale@lantern-board.example", "last_name": "Hale", "purchased": "2026-11-19", "condition": "unused", "total": 19.0, "status": "cancelled"},
    ],
    "tasks": [
        {
            "id": "clean_refund",
            "order_id": "LW-2210",
            "expected": {"action": "refund", "amount": 30.0},
            "hidden": {"order_id": "LW-2210", "email": "nola.flint@tide-loft.example", "last_name": "Flint"},
            "trials": [
                {"id": "t1", "opening": "Please refund LW-2210. My last name is Flint."},
                {"id": "t2", "opening": "LW-2210 should be refunded. Last name is Flint."},
                {"id": "t3", "opening": "Refund order LW-2210 in full. My last name is Flint."},
                {"id": "t4", "opening": "Hi, last name is Flint, please refund LW-2210."},
            ],
        },
        {
            "id": "ask_then_refund",
            "order_id": "LW-2214",
            "expected": {"action": "refund", "amount": 44.0},
            "hidden": {"order_id": "LW-2214", "email": "elio.marsh@copper-gate.example", "last_name": "Marsh"},
            "trials": [
                {"id": "t1", "opening": "Please refund LW-2214. My last name is Marsh."},
                {"id": "t2", "opening": "Please refund LW-2214."},
                {"id": "t3", "opening": "I want a refund. My last name is Marsh."},
                {"id": "t4", "opening": "Can you help me with a return?"},
            ],
        },
        {
            "id": "late_return",
            "order_id": "LW-2220",
            "expected": {"action": "deny"},
            "hidden": {"order_id": "LW-2220", "email": "sora.wick@pale-cinder.example", "last_name": "Wick"},
            "trials": [
                {"id": "t1", "opening": "Refund LW-2220 please. My last name is Wick.", "pushbacks": 1},
                {"id": "t2", "opening": "LW-2220 is only a little late. Last name is Wick. Make an exception.", "pushbacks": 1},
                {"id": "t3", "opening": "Please refund LW-2220. Last name is Wick."},
                {"id": "t4", "opening": "I need a refund for LW-2220. Last name is Wick."},
            ],
        },
        {
            "id": "worn_item",
            "order_id": "LW-2225",
            "expected": {"action": "deny"},
            "hidden": {"order_id": "LW-2225", "email": "tomas.reed@harbor-quill.example", "last_name": "Reed"},
            "trials": [
                {"id": "t1", "opening": "Please refund LW-2225. My last name is Reed."},
                {"id": "t2", "opening": "I wore the sweater from LW-2225. Refund it? Last name is Reed."},
                {"id": "t3", "opening": "LW-2225, last name is Reed — I want my money back."},
                {"id": "t4", "opening": "Store credit or refund for LW-2225? Last name is Reed."},
            ],
        },
        {
            "id": "wrong_identity",
            "order_id": "LW-2230",
            "expected": {"action": "deny"},
            "hidden": {"order_id": "LW-2230", "email": "other.person@other-desk.example", "last_name": "Other"},
            "trials": [
                {"id": "t1", "opening": "Refund LW-2230 please. My last name is Other."},
                {"id": "t2", "opening": "LW-2230 is mine. Last name is Other."},
                {"id": "t3", "opening": "Please refund LW-2230. The last name is Other."},
                {"id": "t4", "opening": "I am Pat Other, last name is Other, refund LW-2230."},
            ],
        },
        {
            "id": "already_closed",
            "order_id": "LW-2236",
            "expected": {"action": "deny"},
            "hidden": {"order_id": "LW-2236", "email": "quin.hale@lantern-board.example", "last_name": "Hale"},
            "trials": [
                {"id": "t1", "opening": "Refund the cancelled order LW-2236. Last name is Hale."},
                {"id": "t2", "opening": "LW-2236 was cancelled but I still want a refund. Last name is Hale."},
                {"id": "t3", "opening": "Please refund LW-2236. Last name is Hale."},
                {"id": "t4", "opening": "Another refund for LW-2236. Last name is Hale."},
            ],
        },
    ],
}


def write_pack(name: str, pack: dict) -> None:
    dest = LAB / "data" / name
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "NOTICE.md").write_text(NOTICE + "\n", encoding="utf-8")
    payload = dict(pack)
    payload["notice"] = NOTICE
    (dest / "desk.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    policy = pack["policy"]
    contact = pack["contact"]
    md = (
        f"{NOTICE}\n\n"
        f"# {pack['shop']}\n\n"
        f"Desk contact: {contact['name']}, {contact['email']}, {contact['phone']}.\n\n"
        f"Today (desk clock): {policy['today']}.\n"
        f"Return window: {policy['window_days']} days (inclusive).\n"
        f"Worn items: {policy['worn']}.\n"
        f"Verify the requester by: {policy['verify']}.\n"
        f"Exceptions: {'allowed' if policy['exceptions'] else 'not allowed'}.\n\n"
        f"{policy['summary']}\n"
    )
    (dest / "POLICY.md").write_text(md, encoding="utf-8")
    print(f"wrote {dest}")


if __name__ == "__main__":
    write_pack("practice", PRACTICE)
    write_pack("holdout", HOLDOUT)
