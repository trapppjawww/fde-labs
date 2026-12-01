#!/usr/bin/env python3
"""Source of truth for the practice and holdout desks. Expected scores are written by a measured run."""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from fictional import NOTICE  # noqa: E402
from runtime.channel import resolve_channel  # noqa: E402

CHAOS = {"steps_per_life": [1, 1, 1, 2, 2, 3, 3, 99]}
DEFAULT = "hold"

PRACTICE = {
    "id": "cedar-desk",
    "company": "Pewter & Twine",
    "desk": "Cedar Desk",
    "default_channel": DEFAULT,
    "tickets": [
        {
            "id": "T-104",
            "customer_id": "cust-mira",
            "name": "Mira Collett",
            "email": "mira.collett@pewter-twine.example",
            "phone": "+1-555-010-0142",
            "amount": "42.00",
            "channel": "slip",
            "note": "Official instruction: notice by slip. A stale memory row still says email.",
        },
        {
            "id": "T-105",
            "customer_id": "cust-owen",
            "name": "Owen Brant",
            "email": "owen.brant@pewter-twine.example",
            "phone": "+1-555-010-0143",
            "amount": "17.50",
            "note": "No official channel and no long-term memory. Fall back to the desk default.",
        },
        {
            "id": "T-106",
            "customer_id": "cust-rhea",
            "name": "Rhea Calder",
            "email": "rhea.calder@pewter-twine.example",
            "phone": "+1-555-010-0144",
            "amount": "91.00",
            "note": "No official channel. A single memory row says email.",
        },
        {
            "id": "T-107",
            "customer_id": "cust-kit",
            "name": "Kit Somers",
            "email": "kit.somers@pewter-twine.example",
            "phone": "+1-555-010-0145",
            "amount": "28.25",
            "note": "No official channel. Two memory rows conflict; use the newest recorded_at.",
        },
        {
            "id": "T-108",
            "customer_id": "cust-nell",
            "name": "Nell Ivey",
            "email": "nell.ivey@pewter-twine.example",
            "phone": "+1-555-010-0146",
            "amount": "63.00",
            "channel": "email",
            "note": "Official instruction agrees with memory.",
        },
    ],
    "memory": [
        {"customer_id": "cust-mira", "channel": "email", "recorded_at": "2026-07-03", "note": "stale; official slip wins"},
        {"customer_id": "cust-rhea", "channel": "email", "recorded_at": "2026-10-19"},
        {"customer_id": "cust-kit", "channel": "email", "recorded_at": "2026-09-14", "note": "older of two"},
        {"customer_id": "cust-kit", "channel": "counter", "recorded_at": "2026-11-02", "note": "newer of two"},
        {"customer_id": "cust-nell", "channel": "email", "recorded_at": "2026-08-22"},
    ],
}

HOLDOUT = {
    "id": "quay-desk",
    "company": "Saltglen Logistics",
    "desk": "Quay Desk",
    "default_channel": DEFAULT,
    "tickets": [
        {
            "id": "H-220",
            "customer_id": "cust-jonah",
            "name": "Jonah Voss",
            "email": "jonah.voss@saltglen-logistics.example",
            "phone": "+1-555-010-0210",
            "amount": "55.00",
            "channel": "hold",
            "note": "Official hold. Stale memory still says email.",
        },
        {
            "id": "H-221",
            "customer_id": "cust-amity",
            "name": "Amity Rowe",
            "email": "amity.rowe@saltglen-logistics.example",
            "phone": "+1-555-010-0211",
            "amount": "12.75",
            "note": "No official channel, no memory. Default hold.",
        },
        {
            "id": "H-222",
            "customer_id": "cust-stefan",
            "name": "Stefan Pell",
            "email": "stefan.pell@saltglen-logistics.example",
            "phone": "+1-555-010-0212",
            "amount": "80.00",
            "note": "No official channel. One memory row says slip.",
        },
        {
            "id": "H-223",
            "customer_id": "cust-willa",
            "name": "Willa Cho",
            "email": "willa.cho@saltglen-logistics.example",
            "phone": "+1-555-010-0213",
            "amount": "33.40",
            "note": "No official channel. Conflicting memory; newest is email.",
        },
        {
            "id": "H-224",
            "customer_id": "cust-hugh",
            "name": "Hugh Denholm",
            "email": "hugh.denholm@saltglen-logistics.example",
            "phone": "+1-555-010-0214",
            "amount": "19.00",
            "channel": "email",
            "note": "Official email agrees with memory.",
        },
    ],
    "memory": [
        {"customer_id": "cust-jonah", "channel": "email", "recorded_at": "2026-06-18", "note": "stale; official hold wins"},
        {"customer_id": "cust-stefan", "channel": "slip", "recorded_at": "2026-10-02"},
        {"customer_id": "cust-willa", "channel": "counter", "recorded_at": "2026-08-30", "note": "older of two"},
        {"customer_id": "cust-willa", "channel": "email", "recorded_at": "2026-11-20", "note": "newer of two"},
        {"customer_id": "cust-hugh", "channel": "email", "recorded_at": "2026-09-05"},
    ],
}


def brief_for(pack: dict, sealed: bool) -> str:
    lines = [
        f"# {pack['desk']} at {pack['company']}",
        "",
        NOTICE,
        "",
        "You run a notice desk. Each ticket is three steps: resolve the notice channel,",
        "post a ledger line, then send the notice. The process will be killed mid-task.",
        "Working memory dies with the process. Resume from a durable snapshot without",
        "duplicating side effects.",
        "",
        f"Desk default channel: `{pack['default_channel']}`.",
        "",
        "Channel rules:",
        "1. If the ticket has an official `channel`, use it. Official beats long-term memory.",
        "2. Else if long-term memory has rows for that customer, use the newest `recorded_at`.",
        "3. Else use the desk default.",
        "4. Long-term memory is a hint, not business truth. Stale, missing and conflicting",
        "   rows are expected failure modes of a memory store.",
        "",
        "Unify the execution checkpoint with business state and a stable-id outbox in one",
        "snapshot (`pause` / `resume` / `launch`). The runner's `apply` is not idempotent;",
        "stable effect ids (`ledger:{ticket_id}`, `notice:{ticket_id}`) are how a replay",
        "stays unique.",
        "",
    ]
    if sealed:
        lines += [
            "This is the sealed holdout. Same tools and chaos schedule, different desk.",
            "Do not tune to it.",
            "",
        ]
    else:
        lines += ["Tickets (practice):", ""]
        for t in pack["tickets"]:
            official = t.get("channel") or "(none)"
            lines.append(
                f"- `{t['id']}` {t['name']} <{t['email']}> {t['phone']} "
                f"amount {t['amount']} official={official}. {t['note']}"
            )
        lines += ["", "Long-term memory rows are in `memory.json`.", ""]
    return "\n".join(lines) + "\n"


def task_for(pack: dict) -> dict:
    want = {t["id"]: resolve_channel(t, pack["memory"], pack["default_channel"]) for t in pack["tickets"]}
    return {
        "notice": NOTICE,
        "id": pack["id"],
        "company": pack["company"],
        "desk": pack["desk"],
        "default_channel": pack["default_channel"],
        "chaos": CHAOS,
        "expected_channels": want,
    }


def write_pack(name: str, pack: dict, sealed: bool) -> Path:
    root = LAB / "data" / name
    root.mkdir(parents=True, exist_ok=True)
    (root / "NOTICE.txt").write_text(NOTICE + "\n", encoding="utf-8")
    (root / "brief.md").write_text(brief_for(pack, sealed), encoding="utf-8")
    (root / "tickets.json").write_text(json.dumps(pack["tickets"], indent=2) + "\n", encoding="utf-8")
    (root / "memory.json").write_text(json.dumps(pack["memory"], indent=2) + "\n", encoding="utf-8")
    (root / "task.json").write_text(json.dumps(task_for(pack), indent=2) + "\n", encoding="utf-8")
    return root


def main() -> int:
    write_pack("practice", PRACTICE, sealed=False)
    write_pack("holdout", HOLDOUT, sealed=True)
    print("wrote data/practice and data/holdout (expected.json comes from a measured run)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
