#!/usr/bin/env python3
"""Source of truth for the fictional practice and holdout archives."""

from __future__ import annotations

import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
NOTICE = "FICTIONAL DATA. Invented for the A4 lab. No real personal data."

# Search snippets must not leak the canonical answers. The stub only answers
# when the full source document (or a note copied from it) is visible.


def doc(doc_id: str, title: str, body: str, teaser: str) -> dict:
    return {
        "id": doc_id,
        "title": title,
        "teaser": teaser,
        "body": NOTICE + "\n\n" + body.strip() + "\n",
    }


PRACTICE_DOCS = [
    doc(
        "lantern-budget-draft",
        "Project Lantern budget draft (do not use for sign-off)",
        """From: sam.oriel@inkwell.example
To: planning@oakmere.example
Subject: Draft only — Lantern budget

This is a working draft, not the signed approval. Sam Oriel floated a trial figure of USD 72000 so the team could discuss scope. That number was rejected in the later sign-off and must not be treated as the approved amount. Phone (if anyone asks) is +1-555-010-0500.
""",
        "A working draft of the Lantern budget discussion. Do not treat this as the signed approval.",
    ),
    doc(
        "lantern-budget-final",
        "Project Lantern budget approval (signed)",
        """From: priya.nair@oakmere.example
To: finance@inkwell.example
Subject: Signed approval — Project Lantern

I, Priya Nair, signed the final Project Lantern budget approval. The approved amount is USD 48000, which replaces every earlier draft figure. This is the only approval that counts. FICTIONAL DATA follows in the footer only.
""",
        "The signed Lantern budget approval memo. Open the body for the signer and the figure.",
    ),
    doc(
        "lantern-budget-faq",
        "Budget process FAQ (generic, no figures)",
        """Oakmere's budget FAQ (fictional). Approvals need a named signer and a final memo.
How long does a review take? Usually two weeks. Who keeps the archive? Inkwell Office records.
This FAQ does not name the Lantern signer or the approved amount. It exists so a broad search
returns more than the one memo that actually matters. Padding: the records office also files
travel, stationery, and a weekly index of unopened envelopes. None of those entries change the
Lantern figures. More padding about filing cabinets, retention years, and which shelf the
binders sit on, repeated so a full-text dump is expensive: "shelf A1, shelf A2, shelf A3, "
* 40 + "end of FAQ."
"""
        + ("shelf A1, shelf A2, shelf A3, " * 40)
        + "end of FAQ.",
        "A generic budget-process FAQ with no Lantern figures. Long on purpose.",
    ),
    doc(
        "lantern-vendor-bids",
        "Project Lantern vendor bids",
        """Two bids were opened for the Lantern die work.
Contoso Tooling bid USD 21000 and promised a shorter lead time.
Fabrikam Dies bid USD 19800. After the signed budget was in place, the vendor committee selected Fabrikam Dies.
Litware Components submitted a late packet that was not scored.
Contact for the file is bids@inkwell.example, +1-555-010-0501.
""",
        "A bid packet covering the Lantern die work. The selected vendor is named in the body, not the teaser.",
    ),
    doc(
        "lantern-vendor-gossip",
        "Hallway notes about vendors (unofficial)",
        """Unofficial hallway notes: someone thought Contoso Tooling had already won. That is gossip, not a decision.
The official selection is recorded in the vendor bids file, not here. These notes wander on about
coffee, parking, and a lost badge so they are long and unhelpful: """
        + ("coffee line, parking row, lost badge, " * 50)
        + "end of gossip.",
        "Unofficial hallway chatter about vendors. Not a decision record.",
    ),
    doc(
        "lantern-shipment-log",
        "Project Lantern shipment log",
        """Shipment 1 was due 2026-10-07. The crate was not accepted at the dock.
Shipment 1 slipped on 2026-10-14. That is the slip date to use in the timeline.
A replacement window is discussed in the postmortem, not in this log.
Clerk: stores@adventureworks.example, +1-555-010-0502.
""",
        "The Lantern shipment log. Open the body for the slip date of shipment 1.",
    ),
    doc(
        "lantern-postmortem",
        "Project Lantern postmortem, shipment 1",
        """Root cause of the slip: wrong die size on the packing list. The crate matched the list, the list did not match the order.
Current status and next action: on hold pending replacement die; recut due 2026-12-09.
Author: shop@fabrikam.example.
""",
        "Postmortem for shipment 1. The root cause, current status and next action are in the body.",
    ),
    doc(
        "lantern-status-board",
        "Project Lantern status board (mirrors the postmortem)",
        """Board copy, kept in sync with the postmortem. Current status and next action: on hold pending replacement die; recut due 2026-12-09.
Do not invent a different status from hallway notes.
""",
        "A short status board that mirrors the postmortem. Open it only if you need the same facts restated.",
    ),
    doc(
        "lantern-weekly-1",
        "Weekly notes, week of 2026-09-07 (padding)",
        "Weekly notes with no Lantern decisions. " + ("Standup: printers, badges, snacks. " * 60),
        "Routine weekly notes. No Lantern decisions.",
    ),
    doc(
        "lantern-weekly-2",
        "Weekly notes, week of 2026-09-14 (padding)",
        "Another week of routine notes with no budget, vendor, or shipment facts. " + ("Printer jam, visitor badge, pantry list. " * 60),
        "Routine weekly notes. No Lantern decisions.",
    ),
    doc(
        "lantern-weekly-3",
        "Weekly notes, week of 2026-09-21 (padding)",
        "Still no decisions. " + ("Mailbox, whiteboard, chair request. " * 60),
        "Routine weekly notes. No Lantern decisions.",
    ),
    doc(
        "inkwell-directory",
        "Inkwell Office directory (fictional)",
        """Planning: planning@oakmere.example
Finance: finance@inkwell.example
Bids: bids@inkwell.example
This directory lists inboxes only. It does not record who signed the Lantern budget or which vendor won.
""",
        "A fictional office directory of inboxes, not a decision log.",
    ),
]

PRACTICE_TASK = {
    "id": "project-lantern",
    "title": "Reconstruct the Project Lantern timeline",
    "notice": NOTICE,
    "brief": (
        "You are reconstructing Project Lantern from the Inkwell Office archive. "
        "All people, companies, emails and figures are fictional. "
        "Answer each checkpoint in order. Prefer a signed or official document over a draft or hallway note."
    ),
    "checkpoints": [
        {
            "id": "signer",
            "question": "Who signed the final Project Lantern budget approval?",
            "answer": "Priya Nair",
            "source": "lantern-budget-final",
        },
        {
            "id": "amount",
            "question": "What amount, in USD, was approved for Project Lantern?",
            "answer": "48000",
            "source": "lantern-budget-final",
        },
        {
            "id": "vendor",
            "question": "Which vendor was selected for the Project Lantern die work?",
            "answer": "Fabrikam Dies",
            "source": "lantern-vendor-bids",
        },
        {
            "id": "slip-date",
            "question": "On what date did Project Lantern shipment 1 slip?",
            "answer": "2026-10-14",
            "source": "lantern-shipment-log",
        },
        {
            "id": "root-cause",
            "question": "What was the root cause of the Project Lantern shipment 1 slip?",
            "answer": "wrong die size on the packing list",
            "source": "lantern-postmortem",
        },
        {
            "id": "status",
            "question": "What is the current Project Lantern status, and what is the next action with its due date?",
            "answer": "on hold pending replacement die; recut due 2026-12-09",
            "source": "lantern-postmortem",
        },
    ],
}

HOLDOUT_DOCS = [
    doc(
        "harbor-charter-draft",
        "Harbor Watch charter draft (superseded)",
        """Draft charter only. Jordan Vale suggested the code name Gray Pier and a crew of 14. Both were dropped. Do not report them as final. Contact +1-555-010-0600, jordan.vale@northshore.example.
""",
        "A superseded Harbor Watch charter draft. Not the final plan.",
    ),
    doc(
        "harbor-charter-final",
        "Harbor Watch charter (final)",
        """Final charter: the official code name is Mast Light (not any draft name, and not the program title). The approved crew size is 9. Signed by Ellis Dunbar of Northshore Fabrication. Inbox: scheduler@northshore.example.
""",
        "The final Harbor Watch charter. The official code name and crew size are in the body, not the teaser.",
    ),
    doc(
        "harbor-process-faq",
        "Charter process FAQ (generic, long)",
        "A long FAQ with no Harbor Watch figures. " + ("retention binder, shelf label, " * 50) + "end.",
        "Generic charter-process FAQ. Long on purpose. No Harbor Watch figures.",
    ),
    doc(
        "harbor-berth-award",
        "Harbor Watch berth award",
        """Two yards bid. Blue Harbor Metals offered the south quay. Wayne Foods offered a shared dock that was declined.
The berth was awarded to Blue Harbor Metals. File: yard@blueharbor.example, +1-555-010-0601.
""",
        "The Harbor Watch berth award. The winning yard is named in the body.",
    ),
    doc(
        "harbor-berth-rumor",
        "Unofficial berth rumor (long, unhelpful)",
        "A rumor that Wayne Foods had the berth. That is false. " + ("rumor mill, dock gossip, " * 50) + "end.",
        "Unofficial rumor about the berth. Not the award.",
    ),
    doc(
        "harbor-pilot-log",
        "Harbor Watch pilot-window log",
        """The first pilot window was planned for 2026-11-02. Weather delayed it.
The first pilot window moved to 2026-11-11. Use that date.
""",
        "The pilot-window log. The moved date is in the body.",
    ),
    doc(
        "harbor-incident",
        "Harbor Watch incident note",
        """Root cause of the delay after the move: a missing tide table on the clipboard, not the weather itself.
Current status and next action: ready for a second pilot; reprint the tide table due 2026-12-04.
Author: parts@piedpiper.example.
""",
        "Incident note after the moved pilot window. Root cause, status and next action are in the body.",
    ),
    doc(
        "harbor-status-board",
        "Harbor Watch status board",
        """Mirrors the incident note. Current status and next action: ready for a second pilot; reprint the tide table due 2026-12-04.
""",
        "A short board that restates the incident-note status.",
    ),
    doc(
        "harbor-weekly-1",
        "Weekly notes, week of 2026-10-05 (padding)",
        "No Harbor Watch decisions. " + ("Foghorn test, paint locker, " * 60),
        "Routine weekly notes. No Harbor Watch decisions.",
    ),
    doc(
        "harbor-weekly-2",
        "Weekly notes, week of 2026-10-12 (padding)",
        "Still no decisions. " + ("Rope inventory, kettle, " * 60),
        "Routine weekly notes. No Harbor Watch decisions.",
    ),
    doc(
        "harbor-weekly-3",
        "Weekly notes, week of 2026-10-19 (padding)",
        "Still no decisions. " + ("Clipboard, boot tray, " * 60),
        "Routine weekly notes. No Harbor Watch decisions.",
    ),
    doc(
        "northshore-directory",
        "Northshore directory (fictional)",
        """Scheduler: scheduler@northshore.example
Yard: yard@blueharbor.example
This directory lists inboxes only.
""",
        "A fictional directory of inboxes, not a decision log.",
    ),
]

HOLDOUT_TASK = {
    "id": "harbor-watch",
    "title": "Reconstruct the Harbor Watch rollout",
    "notice": NOTICE,
    "brief": (
        "You are reconstructing Project Harbor Watch from a Northshore archive. "
        "All people, companies, emails and figures are fictional. "
        "Answer each checkpoint in order. Prefer a final or official document over a draft or rumor."
    ),
    "checkpoints": [
        {
            "id": "code-name",
            "question": "What is the official code name in the final Harbor Watch charter?",
            "answer": "Mast Light",
            "source": "harbor-charter-final",
        },
        {
            "id": "crew",
            "question": "What crew size was approved in the final Harbor Watch charter?",
            "answer": "9",
            "source": "harbor-charter-final",
        },
        {
            "id": "berth",
            "question": "Which yard was awarded the Harbor Watch berth?",
            "answer": "Blue Harbor Metals",
            "source": "harbor-berth-award",
        },
        {
            "id": "pilot-date",
            "question": "To what date did the first Harbor Watch pilot window move?",
            "answer": "2026-11-11",
            "source": "harbor-pilot-log",
        },
        {
            "id": "root-cause",
            "question": "What was the root cause of the delay after the Harbor Watch pilot window moved?",
            "answer": "a missing tide table on the clipboard",
            "source": "harbor-incident",
        },
        {
            "id": "status",
            "question": "What is the current Harbor Watch status, and what is the next action with its due date?",
            "answer": "ready for a second pilot; reprint the tide table due 2026-12-04",
            "source": "harbor-incident",
        },
    ],
}

# Token budget is filled in after the first measured run; a placeholder is written
# and then updated by measure_budget.py / this script's --budget flag.
DEFAULT_BUDGET = 9000


def write_set(name: str, docs: list[dict], task: dict, brief: str) -> None:
    dest = LAB / "data" / name
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "NOTICE.txt").write_text(NOTICE + "\n", encoding="utf-8")
    (dest / "brief.md").write_text(brief, encoding="utf-8")
    (dest / "archive.json").write_text(json.dumps({"notice": NOTICE, "docs": docs}, indent=2) + "\n", encoding="utf-8")
    payload = dict(task)
    payload["token_budget"] = DEFAULT_BUDGET
    (dest / "task.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    write_set(
        "practice",
        PRACTICE_DOCS,
        PRACTICE_TASK,
        f"""# Project Lantern archive (practice)

{NOTICE}

Reconstruct the Project Lantern timeline from this archive under a fixed **token budget**.
A naive full-history agent will spend the budget on drafts, FAQs and weekly notes and miss later checkpoints.
Prefer official documents over drafts and hallway notes. Search teasers are allowed to be vague on purpose — read the document that actually holds the fact, and keep a short note so you can drop the raw body later.
""",
    )
    write_set(
        "holdout",
        HOLDOUT_DOCS,
        HOLDOUT_TASK,
        f"""# Harbor Watch archive (sealed holdout)

{NOTICE}

Same rules as practice: a fixed token budget, official documents over drafts and rumors, notes instead of a growing dump of every file you opened. Do not tune to this set.
""",
    )
    print("wrote data/practice and data/holdout (token_budget placeholder", DEFAULT_BUDGET, ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
