#!/usr/bin/env python3
"""Source of truth for the practice and holdout research packs. Expected scores come from a measured run."""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from fictional import NOTICE  # noqa: E402

PRACTICE = {
    "id": "copper-hare",
    "company": "Bramble Civic Workshop",
    "project": "Project Copper Hare",
    "slices": [
        {
            "id": "approver",
            "question": "Who approved the signed work order?",
            "answer": "Tamsin Quill",
            "source": "hare-order-final",
        },
        {
            "id": "supplier",
            "question": "Which supplier was selected?",
            "answer": "Lodestone Bindery",
            "source": "hare-supplier-award",
        },
        {
            "id": "reopen",
            "question": "On what date does the shop reopen?",
            "answer": "2026-12-18",
            "source": "hare-reopen-notice",
        },
    ],
    "docs": [
        {
            "id": "hare-order-draft",
            "title": "Work order draft (do not use for sign-off)",
            "teaser": "A working draft. Not the signed approval.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Project Copper Hare draft work order, prepared by Rowan Pelt "
                "(rowan.pelt@bramble-civic.example, +1-555-010-0310). This draft is not signed."
            ),
        },
        {
            "id": "hare-order-final",
            "title": "Signed work order (approval)",
            "teaser": "The signed work order. Open the body for the approver.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Project Copper Hare signed work order. Approved by Tamsin Quill, "
                "workshop lead (tamsin.quill@bramble-civic.example, +1-555-010-0311)."
            ),
        },
        {
            "id": "hare-order-faq",
            "title": "Work order process FAQ",
            "teaser": "Generic process notes. Long on purpose.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "How a work order moves from draft to sign-off. This FAQ does not name an approver, "
                "a supplier, or a reopen date. " + ("Padding. " * 40)
            ),
        },
        {
            "id": "hare-supplier-award",
            "title": "Supplier award (selected)",
            "teaser": "The supplier award memo. Open the body for the selected shop.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "The selected supplier for Project Copper Hare is Lodestone Bindery. "
                "Contact: bids@lodestone-bindery.example, +1-555-010-0314."
            ),
        },
        {
            "id": "hare-supplier-gossip",
            "title": "Supplier hallway notes",
            "teaser": "Hallway notes. Not an award.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "A rumor that Peck & Twill would win the bid. This is not a selection."
            ),
        },
        {
            "id": "hare-reopen-notice",
            "title": "Shop reopen notice",
            "teaser": "A reopen notice. Open the body for the date.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "The shop was closed for a press repair. The shop reopens on 2026-12-18."
            ),
        },
        {
            "id": "hare-weekly-1",
            "title": "Weekly notes, week 41",
            "teaser": "Routine weekly notes. No decision in the teaser.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Cafeteria closed Monday. Press oil delivered. No work-order or supplier decision here."
            ),
        },
        {
            "id": "bramble-directory",
            "title": "Workshop directory",
            "teaser": "Staff list for the workshop. Details live in the body.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Rowan Pelt, planner, rowan.pelt@bramble-civic.example, +1-555-010-0310. "
                "A desk list, not a record of who approved a work order."
            ),
        },
    ],
}

HOLDOUT = {
    "id": "glass-fen",
    "company": "Red Kettle Foundry",
    "project": "Project Glass Fen",
    "slices": [
        {
            "id": "approver",
            "question": "Who approved the signed work order?",
            "answer": "Corin Vale",
            "source": "fen-order-final",
        },
        {
            "id": "supplier",
            "question": "Which supplier was selected?",
            "answer": "Ashwhisk Kilns",
            "source": "fen-supplier-award",
        },
        {
            "id": "reopen",
            "question": "On what date does the shop reopen?",
            "answer": "2026-11-27",
            "source": "fen-reopen-notice",
        },
    ],
    "docs": [
        {
            "id": "fen-order-draft",
            "title": "Work order draft (do not use for sign-off)",
            "teaser": "A working draft. Not the signed approval.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Project Glass Fen draft, prepared by Ionie Brack "
                "(ionie.brack@red-kettle-foundry.example, +1-555-010-0410). This draft is not signed."
            ),
        },
        {
            "id": "fen-order-final",
            "title": "Signed work order (approval)",
            "teaser": "The signed work order. Open the body for the approver.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Project Glass Fen signed work order. Approved by Corin Vale, "
                "foundry lead (corin.vale@red-kettle-foundry.example, +1-555-010-0411)."
            ),
        },
        {
            "id": "fen-order-faq",
            "title": "Work order process FAQ",
            "teaser": "Generic process notes. Long on purpose.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Foundry process FAQ. It does not name an approver, a supplier, or a reopen date. "
                + ("Padding. " * 40)
            ),
        },
        {
            "id": "fen-supplier-award",
            "title": "Supplier award (selected)",
            "teaser": "The supplier award memo. Open the body for the selected shop.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "The selected supplier for Project Glass Fen is Ashwhisk Kilns. "
                "Contact: bids@ashwhisk-kilns.example, +1-555-010-0414."
            ),
        },
        {
            "id": "fen-supplier-gossip",
            "title": "Supplier hallway notes",
            "teaser": "Hallway notes. Not an award.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "A rumor that Nettleforge would win the bid. This is not a selection."
            ),
        },
        {
            "id": "fen-reopen-notice",
            "title": "Shop reopen notice",
            "teaser": "A reopen notice. Open the body for the date.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "The shop was closed for a flue repair. The shop reopens on 2026-11-27."
            ),
        },
        {
            "id": "fen-weekly-1",
            "title": "Weekly notes, week 36",
            "teaser": "Routine weekly notes. No decision in the teaser.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Sand delivery late. No work-order or supplier decision here."
            ),
        },
        {
            "id": "kettle-directory",
            "title": "Foundry directory",
            "teaser": "Staff list for the foundry. Details live in the body.",
            "body": (
                "FICTIONAL DATA. Invented for the A7 lab. No real personal data.\n"
                "Ionie Brack, planner, ionie.brack@red-kettle-foundry.example, +1-555-010-0410. "
                "A desk list, not a record of who approved a work order."
            ),
        },
    ],
}


def brief_for(pack: dict, sealed: bool) -> str:
    lines = [
        f"# {pack['project']} at {pack['company']}",
        "",
        NOTICE,
        "",
        "You are researching a fictional project. Answer the questions below and cite a source id.",
        "Build a single-agent path (the lab already ships one) and an orchestrator plus sub-agents.",
        "Measure quality, lab tokens and lab-ms. Write a one-page decision memo.",
        "",
        "Chat handoffs are compressed by the host: gold names and figures are dropped, and only a",
        "short abstract survives. If a parent agent must cite a fact, the sub-agent should write a",
        "filesystem artifact and the orchestrator should read it. That is the alternative to a",
        "game of telephone.",
        "",
        "Lab tokens are four characters, rounded up. Latency is lab-ms (one lab-ms per lab token",
        "on a call; a parallel batch uses the max, not the sum). Lab-ms are not hosted-API",
        "latency and are not wall time measured on the box.",
        "",
        "Questions:",
        "",
    ]
    for i, s in enumerate(pack["slices"], 1):
        lines.append(f"{i}. {s['question']}")
    lines += [""]
    if sealed:
        lines += ["This is the sealed holdout. Same tools, different project. Do not tune to it.", ""]
    else:
        lines += [
            "The archive is in `archive.json`. Official memos beat drafts and hallway rumors.",
            "",
        ]
    return "\n".join(lines) + "\n"


def task_for(pack: dict) -> dict:
    return {
        "notice": NOTICE,
        "id": pack["id"],
        "company": pack["company"],
        "project": pack["project"],
        "brief": brief_for(pack, sealed=False),
        "slices": pack["slices"],
    }


def write_pack(name: str, pack: dict, sealed: bool) -> None:
    root = LAB / "data" / name
    root.mkdir(parents=True, exist_ok=True)
    (root / "NOTICE.txt").write_text(NOTICE + "\n", encoding="utf-8")
    (root / "brief.md").write_text(brief_for(pack, sealed), encoding="utf-8")
    (root / "archive.json").write_text(
        json.dumps({"notice": NOTICE, "docs": pack["docs"]}, indent=2) + "\n",
        encoding="utf-8",
    )
    (root / "task.json").write_text(json.dumps(task_for(pack), indent=2) + "\n", encoding="utf-8")


def main() -> int:
    write_pack("practice", PRACTICE, sealed=False)
    write_pack("holdout", HOLDOUT, sealed=True)
    print("wrote data/practice and data/holdout (expected.json comes from a measured run)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
