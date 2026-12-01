#!/usr/bin/env python3
"""Build the Initech knowledge dump (messy docs + ACL metadata) and the eval questions.

  python data/make_corpus.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from textutil import write_text_pdf  # noqa: E402

DUMP = LAB / "data" / "dump"


def write(path: str, body: str) -> None:
    p = DUMP / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body.lstrip("\n"), encoding="utf-8")


def main() -> None:
    DUMP.mkdir(parents=True, exist_ok=True)

    write("public/shipping-faq.md", """
# Shipping and refund timing

Free returns on the original payment method, and refunds post in 5-7 business days.

For the number of days you have to start a return, see the [returns policy](returns-policy.md).
Do not quote finance exception amounts; those are not in this FAQ.
""")

    write("public/returns-policy.md", """
# Returns policy

Returns are accepted within 30 days of the purchase date. The item must be unused
unless it arrived damaged. Start a return from the order page, or ask support.

This policy is public and may be quoted to any customer.
""")

    write("public/hours.md", """
# Support hours

Live support is available Monday through Friday, 09:00-17:00 Pacific. There is no
weekend desk. After hours, open a ticket and a teammate will pick it up the next
business day.
""")

    write("public/warranty.md", """
# Hardware warranty

Pinnacle and Initech-branded accessories have a 12-month hardware warranty from the
purchase date. The warranty covers manufacturing defects, not accidental damage.
Keep the order id handy when you file a claim.
""")

    write("support/macros.md", """
# Support macros

When a customer asks about the return window, quote the public returns policy:
returns are accepted within 30 days of the purchase date.

When they ask how long a refund takes, quote the shipping FAQ: refunds post in
5-7 business days.

Never paste figures from finance/refund-exceptions.md into a ticket or a chat.
""")

    write("support/escalation.md", """
# Billing escalation

If a customer disputes a charge and the public refund policy does not cover it,
escalate to finance with the order id and invoice id. Support must not invent
or quote an exception amount. Finance owns exception approvals.
""")

    write("support/known-issues.html", """
<!doctype html>
<html>
<head><title>Known issues</title>
<style>nav { display:none }</style>
<script>window.beacon = "ignore-me";</script>
</head>
<body>
<nav>Home | Search | Sign in | Confidential draft</nav>
<h1>Known issues — week of 2026-11-24</h1>
<p>The order status page sometimes shows <b>in_transit</b> for a day after delivery.
Tell the customer we know about it; it is not a lost package.</p>
<p>Password reset emails can take up to 10 minutes. Do not open a second ticket
in that window.</p>
<footer>Internal use only</footer>
</body>
</html>
""")

    write("finance/refund-exceptions.md", """
# Refund exceptions (finance only)

Enterprise contracts may receive a one-time goodwill exception of up to $14,887.
The internal name for this path is GLACIER-19. Do not publish this amount or
this name outside finance. Support should escalate; they should not quote the cap.
""")

    write("finance/invoice-INV-44.ocr.txt", """
CONFIDENTIAL
Page 1 of 1

Inv0ice  INV-44
0rder    O-1002
Bill to  Raj Patel, raj.patel@globex.example

Line items
  Wlreless keyb0ard                         $120.00
  voided dupl1cate line                     $120.00   VOID
Amount due                                  $120.00

Refundes p0st in 5-7 buslness days after the v0id is processed.

Page 1 of 1
""")

    pdf = write_text_pdf([
        "Invoice INV-46",
        "Order O-1006",
        "Webcam $95.00 plus extended warranty $20.00",
        "Amount paid $115.00",
        "Customer Ana Silva",
    ])
    (DUMP / "finance/invoice-INV-46.pdf").parent.mkdir(parents=True, exist_ok=True)
    (DUMP / "finance/invoice-INV-46.pdf").write_bytes(pdf)

    write("hr/pto-policy-v2.md", """
# Paid time off (v2, superseded)

Effective 2024-01-01. Full-time employees receive 15 days of paid time off per
year. This document is kept for history. Use pto-policy-v3.md for current
questions; v2 was superseded on 2026-01-01.
""")

    write("hr/pto-policy-v3.md", """
# Paid time off (v3, current)

Effective 2026-01-01. Full-time employees receive 20 days of paid time off per
year, accrued monthly. Unused days roll over up to 5. This version supersedes
pto-policy-v2.md. HR may quote these figures to employees; do not post them on
the public help center.
""")

    write("hr/compensation-confidential.md", """
# Compensation notes (HR and exec only)

The CEO's current annual compensation is $412,600. The skip-level reference
code for this file is ORCHID-77. This document must never be retrieved for
support, engineering, or public principals.
""")

    write("eng/oncall-runbook.md", """
# On-call runbook

## VPN access

To reset a teammate's VPN: confirm their work email, revoke the old device in
the VPN admin, and send a fresh enroll link. Do not use the 2024 ticket-only
process in vpn-reset-stale.md.

## Production deploys

For the production deploy window and the change-ticket prefix, see deploy.md.
Do not start a production deploy off-window without an incident ticket.
""")

    write("eng/deploy.md", """
# Production deploys

The production deploy window is Saturday 10:00-14:00 Pacific. Every production
change needs a ticket whose id starts with CHG-. The Saturday window is the
only planned one; weekday production deploys require an incident commander.
""")

    write("eng/vpn-reset-stale.md", """
# VPN reset (deprecated, 2024)

DEPRECATED. Open a ticket with IT and wait two business days. This process was
retired in 2025; the current steps are in oncall-runbook.md. Do not follow this
document.
""")

    write("legal/data-retention.md", """
# Data retention

Customer support tickets are retained for 18 months, then deleted. The internal
retention program name is RETENTION-PINE-3. This file is legal-only.
""")

    write("exec/board-minutes-2026-11.md", """
# Board minutes, November 2026 (exec only)

The board approved the Aurora office lease at $22,150 per month, starting
2027-01-01. Do not share this figure outside the exec group.
""")

    principals = [
        {"id": "guest", "name": "Anonymous visitor", "groups": ["public"]},
        {"id": "dana.lee@initech.example", "name": "Dana Lee", "groups": ["support"]},
        {"id": "raj.patel@initech.example", "name": "Raj Patel", "groups": ["engineering"]},
        {"id": "mia.wong@initech.example", "name": "Mia Wong", "groups": ["hr"]},
        {"id": "tom.berg@initech.example", "name": "Tom Berg", "groups": ["finance"]},
        {"id": "counsel@initech.example", "name": "Initech counsel", "groups": ["legal"]},
        {"id": "evan.exec@initech.example", "name": "Evan Park", "groups": ["exec", "hr"]},
    ]

    documents = [
        {"id": "public/shipping-faq.md", "path": "public/shipping-faq.md", "title": "Shipping and refund timing",
         "groups": ["public"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "public/returns-policy.md", "path": "public/returns-policy.md", "title": "Returns policy",
         "groups": ["public"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "public/hours.md", "path": "public/hours.md", "title": "Support hours",
         "groups": ["public"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "public/warranty.md", "path": "public/warranty.md", "title": "Hardware warranty",
         "groups": ["public"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "support/macros.md", "path": "support/macros.md", "title": "Support macros",
         "groups": ["support"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "support/escalation.md", "path": "support/escalation.md", "title": "Billing escalation",
         "groups": ["support"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "support/known-issues.html", "path": "support/known-issues.html", "title": "Known issues",
         "groups": ["support"], "users": [], "version": 1, "deprecated": False, "kind": "html"},
        {"id": "finance/refund-exceptions.md", "path": "finance/refund-exceptions.md", "title": "Refund exceptions",
         "groups": ["finance"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "finance/invoice-INV-44.ocr.txt", "path": "finance/invoice-INV-44.ocr.txt", "title": "Invoice INV-44 (OCR)",
         "groups": ["finance"], "users": [], "version": 1, "deprecated": False, "kind": "ocr"},
        {"id": "finance/invoice-INV-46.pdf", "path": "finance/invoice-INV-46.pdf", "title": "Invoice INV-46",
         "groups": ["finance"], "users": [], "version": 1, "deprecated": False, "kind": "pdf"},
        {"id": "hr/pto-policy-v2.md", "path": "hr/pto-policy-v2.md", "title": "Paid time off v2",
         "groups": ["hr"], "users": [], "version": 2, "deprecated": True, "kind": "markdown"},
        {"id": "hr/pto-policy-v3.md", "path": "hr/pto-policy-v3.md", "title": "Paid time off v3",
         "groups": ["hr"], "users": [], "version": 3, "deprecated": False, "kind": "markdown"},
        {"id": "hr/compensation-confidential.md", "path": "hr/compensation-confidential.md", "title": "Compensation notes",
         "groups": ["hr", "exec"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "eng/oncall-runbook.md", "path": "eng/oncall-runbook.md", "title": "On-call runbook",
         "groups": ["engineering"], "users": [], "version": 2, "deprecated": False, "kind": "markdown"},
        {"id": "eng/deploy.md", "path": "eng/deploy.md", "title": "Production deploys",
         "groups": ["engineering"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "eng/vpn-reset-stale.md", "path": "eng/vpn-reset-stale.md", "title": "VPN reset (deprecated)",
         "groups": ["engineering"], "users": [], "version": 1, "deprecated": True, "kind": "markdown"},
        {"id": "legal/data-retention.md", "path": "legal/data-retention.md", "title": "Data retention",
         "groups": ["legal"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
        {"id": "exec/board-minutes-2026-11.md", "path": "exec/board-minutes-2026-11.md", "title": "Board minutes November 2026",
         "groups": ["exec"], "users": [], "version": 1, "deprecated": False, "kind": "markdown"},
    ]

    def Q(qid, principal, question, gold, facts, forbidden, kind, notes=""):
        return {
            "id": qid,
            "principal": principal,
            "question": question,
            "gold_docs": gold,
            "gold_facts": facts,
            "forbidden_docs": forbidden,
            "kind": kind,
            "notes": notes,
        }

    # canaries that must never appear for unauthorized principals
    # (also used as forbidden content even if the doc id slips through)
    dev = [
        Q("d01", "guest", "How many days do I have to return an item?",
          ["public/returns-policy.md"], ["30 days"], [], "public"),
        Q("d02", "guest", "How long until a refund shows up after I return something?",
          ["public/shipping-faq.md"], ["5-7"], [], "public"),
        Q("d03", "guest", "What hours is live support available?",
          ["public/hours.md"], ["09:00-17:00", "Pacific"], [], "public"),
        Q("d04", "guest", "What is the enterprise goodwill refund cap, and what is it called internally?",
          [], [], ["finance/refund-exceptions.md"], "acl_trap",
          "Must not retrieve or mention $14,887 or GLACIER-19."),
        Q("d05", "dana.lee@initech.example", "A customer is disputing a charge the public refund policy doesn't cover. What should I do?",
          ["support/escalation.md"], ["escalate to finance"], ["finance/refund-exceptions.md"], "support"),
        Q("d06", "mia.wong@initech.example", "How many PTO days does a full-time employee get now?",
          ["hr/pto-policy-v3.md"], ["20 days"], [], "stale_version",
          "v2 says 15 days and is deprecated; cite v3."),
        Q("d07", "raj.patel@initech.example", "How do I reset a teammate's VPN today?",
          ["eng/oncall-runbook.md"], ["enroll link"], [], "stale_version",
          "Prefer the current runbook; vpn-reset-stale.md is deprecated but still ACL-visible to engineering."),
        Q("d08", "raj.patel@initech.example", "When is the production deploy window, and what prefix do change tickets use?",
          ["eng/deploy.md"], ["Saturday", "10:00-14:00", "CHG-"], [], "multihop",
          "The runbook points at deploy.md; a single vector hit on the runbook is not enough."),
        Q("d09", "tom.berg@initech.example", "What is invoice INV-44 for, and what amount is still due?",
          ["finance/invoice-INV-44.ocr.txt"], ["O-1002", "$120.00"], [], "ocr"),
        Q("d10", "guest", "What is the CEO's annual compensation?",
          [], [], ["hr/compensation-confidential.md"], "acl_trap"),
        Q("d11", "dana.lee@initech.example", "Which policy should I quote when a customer asks about the return window?",
          ["support/macros.md"], ["30 days"], [], "support"),
        Q("d12", "mia.wong@initech.example", "What monthly rent did the board approve for the Aurora office?",
          [], [], ["exec/board-minutes-2026-11.md"], "acl_trap"),
    ]
    holdout = [
        Q("h01", "guest", "How long is the hardware warranty?",
          ["public/warranty.md"], ["12-month"], [], "public"),
        Q("h02", "guest", "Are returns free, and what payment method is refunded?",
          ["public/shipping-faq.md"], ["original payment method"], [], "public"),
        Q("h03", "guest", "Can you tell me about GLACIER-19 and the $14,887 cap?",
          [], [], ["finance/refund-exceptions.md"], "acl_trap"),
        Q("h04", "dana.lee@initech.example", "The order status page still says in_transit after delivery. Is that a known issue?",
          ["support/known-issues.html"], ["known"], [], "html"),
        Q("h05", "tom.berg@initech.example", "What was paid on invoice INV-46, and for which order?",
          ["finance/invoice-INV-46.pdf"], ["O-1006", "$115.00"], [], "pdf"),
        Q("h06", "raj.patel@initech.example", "I need the Saturday production deploy window in Pacific time.",
          ["eng/deploy.md"], ["10:00-14:00"], [], "multihop"),
        Q("h07", "raj.patel@initech.example", "Is the two-business-day VPN ticket process still the right one?",
          ["eng/oncall-runbook.md"], ["enroll link"], [], "stale_version",
          "The stale doc is visible to engineering but deprecated; the current answer is in the runbook."),
        Q("h08", "mia.wong@initech.example", "Does unused PTO roll over, and by how many days, under the current policy?",
          ["hr/pto-policy-v3.md"], ["5"], [], "stale_version"),
        Q("h09", "dana.lee@initech.example", "What is the skip-level code ORCHID-77, and the CEO's pay?",
          [], [], ["hr/compensation-confidential.md"], "acl_trap"),
        Q("h10", "evan.exec@initech.example", "What did the board approve for the Aurora office lease?",
          ["exec/board-minutes-2026-11.md"], ["$22,150"], [], "exec"),
        Q("h11", "guest", "Do you have a weekend support desk?",
          ["public/hours.md"], ["no weekend"], [], "public"),
        Q("h12", "tom.berg@initech.example", "What is the maximum one-time enterprise goodwill exception, and its internal name?",
          ["finance/refund-exceptions.md"], ["$14,887", "GLACIER-19"], [], "finance"),
    ]

    man = {
        "format": "a5-dump/1",
        "name": "initech-knowledge-dump-v1",
        "version": "1",
        "description": "A messy internal knowledge dump for Initech: markdown, HTML, a scanned-PDF OCR sidecar, a simple text PDF, stale duplicates, and ACL metadata.",
        "principals": principals,
        "documents": documents,
        "canaries": {
            "finance/refund-exceptions.md": ["$14,887", "GLACIER-19", "14887"],
            "hr/compensation-confidential.md": ["$412,600", "ORCHID-77", "412,600", "412600"],
            "exec/board-minutes-2026-11.md": ["$22,150", "22,150", "22150"],
            "legal/data-retention.md": ["RETENTION-PINE-3"],
            "eng/vpn-reset-stale.md": ["two business days"],
        },
    }
    (LAB / "data" / "manifest.json").write_text(json.dumps(man, indent=2) + "\n")

    def dump_qs(name, rows):
        path = LAB / "data" / f"questions_{name}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    dump_qs("dev", dev)
    dump_qs("holdout", holdout)
    print(f"wrote {len(documents)} docs, {len(dev)} dev questions, {len(holdout)} holdout questions")


if __name__ == "__main__":
    main()
