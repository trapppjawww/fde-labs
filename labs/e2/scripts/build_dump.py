#!/usr/bin/env python3
"""Build the synthetic practice and holdout dumps from the gold tables in this file.

  python scripts/build_dump.py

Every record is fictional. Re-run only if you are changing the gold data;
the committed files under data/ are the lab.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from formats.mboxutil import write_mbox  # noqa: E402
from formats.pdfutil import write_pdf  # noqa: E402
from formats.xlsxutil import write_xlsx  # noqa: E402

NOTICE = "FICTIONAL DATA. Invented for the E2 lab. No real personal data."

# --- gold (practice) -------------------------------------------------------

PRACTICE_CUSTOMERS = [
    {"customer_id": "CUS-001", "name": "Contoso LLC", "email": "billing@contoso.example", "phone": "+1-555-010-0100"},
    {"customer_id": "CUS-002", "name": "Fabrikam, Inc.", "email": "accounts@fabrikam.example", "phone": "+1-555-010-0101"},
    {"customer_id": "CUS-003", "name": "Litware", "email": "billing@litware.example", "phone": "+1-555-010-0102"},
    {"customer_id": "CUS-004", "name": "Adventure Works", "email": "finance@adventureworks.example", "phone": "+1-555-010-0103"},
    {"customer_id": "CUS-005", "name": "Northwind Traders", "email": "pay@northwind.example", "phone": "+1-555-010-0104"},
    {"customer_id": "CUS-006", "name": "Paper Lantern Co.", "email": "hello@paperlantern.example", "phone": "+1-555-010-0105"},
]

PRACTICE_ORDERS = [
    {"order_id": "ORD-100", "customer_id": "CUS-001", "placed_on": "2026-11-18", "status": "shipped", "total_usd": 42.00},
    {"order_id": "ORD-101", "customer_id": "CUS-002", "placed_on": "2026-09-28", "status": "delivered", "total_usd": 18.50},
    {"order_id": "ORD-102", "customer_id": "CUS-003", "placed_on": "2026-11-10", "status": "delivered", "total_usd": 27.00},
    {"order_id": "ORD-103", "customer_id": "CUS-004", "placed_on": "2026-11-30", "status": "processing", "total_usd": 12.00},
    {"order_id": "ORD-104", "customer_id": "CUS-005", "placed_on": "2026-11-22", "status": "shipped", "total_usd": 35.00},
    {"order_id": "ORD-105", "customer_id": "CUS-001", "placed_on": "2026-11-16", "status": "delivered", "total_usd": 15.00},
    {"order_id": "ORD-106", "customer_id": "CUS-002", "placed_on": "2026-11-21", "status": "delivered", "total_usd": 64.00},
    {"order_id": "ORD-107", "customer_id": "CUS-003", "placed_on": "2026-11-20", "status": "delivered", "total_usd": 42.00},
    {"order_id": "ORD-108", "customer_id": "CUS-005", "placed_on": "2026-11-29", "status": "cancelled", "total_usd": 55.00},
    {"order_id": "ORD-109", "customer_id": "CUS-004", "placed_on": "2026-10-15", "status": "delivered", "total_usd": 18.50},
    {"order_id": "ORD-110", "customer_id": "CUS-002", "placed_on": "2026-11-25", "status": "shipped", "total_usd": 22.00},
    {"order_id": "ORD-111", "customer_id": "CUS-001", "placed_on": "2026-11-02", "status": "delivered", "total_usd": 9.50},
    {"order_id": "ORD-112", "customer_id": "CUS-006", "placed_on": "2026-12-01", "status": "processing", "total_usd": 31.00},
    {"order_id": "ORD-113", "customer_id": "CUS-003", "placed_on": "2026-11-08", "status": "cancelled", "total_usd": 14.00},
    {"order_id": "ORD-114", "customer_id": "CUS-005", "placed_on": "2026-11-19", "status": "shipped", "total_usd": 8.00},
]

PRACTICE_INVOICES = [
    {"invoice_id": "INV-1001", "order_id": "ORD-100", "issued_on": "2026-11-20", "amount_usd": 42.00},
    {"invoice_id": "INV-1002", "order_id": "ORD-101", "issued_on": "2026-10-03", "amount_usd": 18.50},
    {"invoice_id": "INV-1005", "order_id": "ORD-105", "issued_on": "2026-11-20", "amount_usd": 15.00},
    {"invoice_id": "INV-1007", "order_id": "ORD-107", "issued_on": "2026-11-24", "amount_usd": 42.00},
    {"invoice_id": "INV-1009", "order_id": "ORD-109", "issued_on": "2026-10-22", "amount_usd": 18.50},
    {"invoice_id": "INV-1110", "order_id": "ORD-110", "issued_on": "2026-11-27", "amount_usd": 22.00},
    {"invoice_id": "INV-1111", "order_id": "ORD-111", "issued_on": "2026-11-06", "amount_usd": 9.50},
]

HOLDOUT_CUSTOMERS = [
    {"customer_id": "CUS-101", "name": "Umbrella Supplies", "email": "billing@umbrellasupplies.example", "phone": "+1-555-010-0200"},
    {"customer_id": "CUS-102", "name": "Blue Harbor Depot", "email": "ap@blueharbor.example", "phone": "+1-555-010-0201"},
    {"customer_id": "CUS-103", "name": "Cedar & Twine", "email": "hello@cedarandtwine.example", "phone": "+1-555-010-0202"},
    {"customer_id": "CUS-104", "name": "Oakmere Desk Co.", "email": "accounts@oakmere.example", "phone": "+1-555-010-0203"},
    {"customer_id": "CUS-105", "name": "Harbor & Pine", "email": "pay@harborpine.example", "phone": "+1-555-010-0204"},
    {"customer_id": "CUS-106", "name": "Quill Garden", "email": "orders@quillgarden.example", "phone": "+1-555-010-0205"},
]

HOLDOUT_ORDERS = [
    {"order_id": "ORD-200", "customer_id": "CUS-101", "placed_on": "2026-11-02", "status": "delivered", "total_usd": 9.50},
    {"order_id": "ORD-201", "customer_id": "CUS-102", "placed_on": "2026-11-25", "status": "shipped", "total_usd": 22.00},
    {"order_id": "ORD-202", "customer_id": "CUS-101", "placed_on": "2026-08-01", "status": "delivered", "total_usd": 89.00},
    {"order_id": "ORD-203", "customer_id": "CUS-104", "placed_on": "2026-11-18", "status": "delivered", "total_usd": 29.00},
    {"order_id": "ORD-204", "customer_id": "CUS-105", "placed_on": "2026-11-30", "status": "cancelled", "total_usd": 210.00},
    {"order_id": "ORD-205", "customer_id": "CUS-103", "placed_on": "2026-10-20", "status": "delivered", "total_usd": 7.00},
    {"order_id": "ORD-206", "customer_id": "CUS-102", "placed_on": "2026-11-06", "status": "shipped", "total_usd": 16.00},
    {"order_id": "ORD-207", "customer_id": "CUS-106", "placed_on": "2026-12-01", "status": "processing", "total_usd": 44.00},
    {"order_id": "ORD-208", "customer_id": "CUS-104", "placed_on": "2026-11-12", "status": "cancelled", "total_usd": 11.00},
    {"order_id": "ORD-209", "customer_id": "CUS-105", "placed_on": "2026-11-21", "status": "shipped", "total_usd": 13.00},
]

HOLDOUT_INVOICES = [
    {"invoice_id": "INV-2001", "order_id": "ORD-200", "issued_on": "2026-11-06", "amount_usd": 9.50},
    {"invoice_id": "INV-2002", "order_id": "ORD-201", "issued_on": "2026-11-27", "amount_usd": 22.00},
    {"invoice_id": "INV-2003", "order_id": "ORD-203", "issued_on": "2026-11-22", "amount_usd": 29.00},
    {"invoice_id": "INV-2005", "order_id": "ORD-205", "issued_on": "2026-10-25", "amount_usd": 7.00},
    {"invoice_id": "INV-2006", "order_id": "ORD-206", "issued_on": "2026-11-08", "amount_usd": 16.00},
]


def _expected(customers, orders, invoices) -> dict:
    return {
        "notice": NOTICE,
        "customers": customers,
        "orders": orders,
        "invoices": invoices,
        "counts": {"customers": len(customers), "orders": len(orders), "invoices": len(invoices)},
    }


def write_notice(folder: Path, title: str) -> None:
    (folder / "NOTICE.txt").write_text(
        f"{NOTICE}\n\n{title}\nAll people, companies, emails, phones, orders and invoices were invented.\n",
        encoding="utf-8",
    )


def write_practice(root: Path) -> None:
    dump = root / "dump"
    (dump / "crm").mkdir(parents=True, exist_ok=True)
    (dump / "invoices").mkdir(parents=True, exist_ok=True)
    (dump / "mail").mkdir(parents=True, exist_ok=True)
    write_notice(dump, "Practice dump for Inkwell Office (fictional).")
    (dump / "README.txt").write_text(
        f"{NOTICE}\n\n"
        "From: morgan.vale@inkwell.example\n"
        "Subject: the export you asked for\n\n"
        "Here is the customer dump. I think the spreadsheet columns are\n"
        "OrderID, Amount, State — and the CRM file has Name, Email, Phone.\n"
        "Please load it and tell us what's messy.\n\n"
        "This description is incomplete on purpose: look at the files.\n",
        encoding="utf-8",
    )

    # CRM: typo header "emial", duplicates, mixed phones, missing phone, ghost row, BOM, mixed ids
    crm = dump / "crm" / "accounts.csv"
    rows = [
        ["Account ID", "Account Name", "emial", "Phone", "Notes"],
        ["CUS-001", "Contoso LLC", "billing@contoso.example", "(555) 010-0100", NOTICE],
        ["", "CONTOSO", "billing@contoso.example", "5550100100", "duplicate of Contoso"],
        ["acct-001", "Contoso, LLC", "billing@contoso.example", "555-010-0100", ""],
        ["CUS-002", "Fabrikam Inc", "accounts@fabrikam.example", "555-010-0101", ""],
        ["CUS-002", "Fabrikam, Inc.", "accounts@fabrikam.example", "+1 555 010 0101", "same firm"],
        ["", "Litware", "billing@litware.example", "", "legacy CUS-003; phone missing"],
        ["acct-004", "Adventure Works", "finance@adventureworks.example", "555-010-0103", ""],
        ["CUS-005", "Northwind Traders", "pay@northwind.example", "555-010-0104", ""],
        ["", "Ghost Row", "N/A", "N/A", "leftover test row; drop it"],
        ["", "", "", "", ""],
    ]
    _write_csv_bom(crm, rows)

    # Spreadsheet: mixed dates (including an Excel serial), typo amounts, status synonyms, footer
    orders_rows = [
        ["Order #", "Date", "Account", "Total", "Status", "Qty"],
        ["ORD-100", "11/18/2026", "Contoso", "$42.00", "Shipped", 10],
        ["ORD-101", 46293, "Fabrikam", 18.50, "delivered", 24],
        ["ORD-102", "10 Nov 2026", "Litware", "USD 27.00", "Delivered ", 1],
        ["ORD-103", "2026-11-30", "Adventure Works", 12, "in fulfillment", 1],
        ["ORD-104", "11/22/26", "Northwind Traders", "35.00", "SHIPPED ", 1],
        ["ORD-105", "2026.11.16", "Contoso LLC", 15, "delivered", 5],
        ["ORD-106", "21 Nov 2026", "Fabrikam", "$64.00", "Delivered", 1],
        ["ORD-107", "2026-11-20", "CUS-003", 420.00, "delivered", 10],
        ["ORD-108", "11/29/2026", "Northwind Traders", "55.00", "processing", 1],
        ["ORD-109", "15 Oct 2026", "Adventure Works", 18.50, "delivered", 24],
        ["ORD-110", "2026.11.25", "Fabrikam Inc", 22, "shipped", 5],
        ["ORD-111", "02 Nov 2026", "Contoso", "9,50", "delivered", 1],
        ["ORD-113", "2026-11-08", "Litware", 14.00, "Canceled", 1],
        ["ORD-114", "19 Nov 2026", "Northwind Traders", 8.00, "shipped", 4],
        ["TOTAL", "", "", 9999, "", ""],
    ]
    notes_rows = [
        ["Correction"],
        [f"ORD-107 total is 42.00, not 420.00. Warehouse typo. {NOTICE}"],
        [f"ORD-111 is 9.50 USD (European decimal comma in the export). {NOTICE}"],
    ]
    write_xlsx(dump / "warehouse" / "orders.xlsx", {"Orders": orders_rows, "Notes": notes_rows})

    bill_to = {c["customer_id"]: c["name"] for c in PRACTICE_CUSTOMERS}
    inv_meta = {
        "INV-1001": ("ORD-100", "CUS-001", "2026-11-20", "42.00"),
        "INV-1002": ("ORD-101", "CUS-002", "2026-10-03", "18.50"),
        "INV-1005": ("ORD-105", "CUS-001", "2026-11-20", "15.00"),
        "INV-1007": ("ORD-107", "CUS-003", "2026-11-24", "42.00"),
        "INV-1009": ("ORD-109", "CUS-004", "2026-10-22", "18.50"),
        "INV-1110": ("ORD-110", "CUS-002", "2026-11-27", "22.00"),
        "INV-1111": ("ORD-111", "CUS-001", "2026-11-06", "9.50"),
    }
    for inv, (order, cus, issued, amount) in inv_meta.items():
        write_pdf(
            dump / "invoices" / f"{inv}.pdf",
            [
                "INKWELL OFFICE — invoice (fictional)",
                f"Invoice {inv}",
                f"Order {order}",
                f"Date {issued}",
                f"Bill to: {bill_to[cus]}",
                f"Amount USD {amount}",
                NOTICE,
            ],
        )
    write_pdf(
        dump / "invoices" / "COVER.pdf",
        [
            "INKWELL OFFICE — cover note (not an invoice)",
            "These invoice PDFs are attached for the data export.",
            NOTICE,
        ],
        title="Cover",
    )

    write_mbox(dump / "mail" / "inbox.mbox", [
        {
            "from": "hello@paperlantern.example",
            "to": "orders@inkwell.example",
            "subject": "Please place an order",
            "date": "Tue, 01 Dec 2026 09:15:00 -0800",
            "body": (
                "Hello,\n\nPlease place order ORD-112 for account CUS-006, Paper Lantern Co.\n"
                "Total USD 31.00, placed 2026-12-01, status processing.\n"
                "Phone +1-555-010-0105.\n\nThanks,\n"
                "Rowan Hale\nPaper Lantern Co.\nhello@paperlantern.example\n\n"
                f"{NOTICE}\n"
            ),
        },
        {
            "from": "pay@northwind.example",
            "to": "orders@inkwell.example",
            "subject": "Cancel ORD-108",
            "date": "Mon, 30 Nov 2026 14:02:00 -0800",
            "body": (
                "Please cancel order ORD-108. We no longer need the chair mat.\n"
                "Casey Bram\nNorthwind Traders\npay@northwind.example\n\n"
                f"{NOTICE}\n"
            ),
        },
        {
            "from": "ellis.dunbar@litware.example",
            "to": "support@inkwell.example",
            "subject": "Our billing phone",
            "date": "Fri, 20 Nov 2026 11:00:00 -0800",
            "body": (
                "Hi, please use billing@litware.example for Litware invoices.\n"
                "Direct line is (555) 010-0102.\n\n"
                "Ellis Dunbar\nLitware\n+1 555 010 0102\n\n"
                f"{NOTICE}\n"
            ),
        },
        {
            "from": "billing@contoso.example",
            "to": "orders@inkwell.example",
            "subject": "Re: ORD-100",
            "date": "Wed, 18 Nov 2026 16:40:00 -0800",
            "body": (
                "Thanks, we already have ORD-100 in the warehouse file — no new order.\n"
                "Just confirming.\n\n"
                f"{NOTICE}\n"
            ),
        },
        {
            "from": "samira.quill@adventureworks.example",
            "to": "support@inkwell.example",
            "subject": "Thanks",
            "date": "Thu, 19 Nov 2026 08:10:00 -0800",
            "body": (
                "Thanks for the folders, nothing to change on the account.\n\n"
                "Samira Quill\nAdventure Works\n\n"
                f"{NOTICE}\n"
            ),
        },
    ])


def write_holdout(root: Path) -> None:
    dump = root / "dump"
    (dump / "crm").mkdir(parents=True, exist_ok=True)
    (dump / "invoices").mkdir(parents=True, exist_ok=True)
    (dump / "mail").mkdir(parents=True, exist_ok=True)
    write_notice(dump, "Sealed holdout dump (fictional). Do not tune the write-up to this folder.")
    (dump / "README.txt").write_text(
        f"{NOTICE}\n\nHoldout export. The columns may not match the practice dump.\n",
        encoding="utf-8",
    )
    rows = [
        ["Account ID", "Account Name", "emial", "Phone", "Notes"],
        ["CUS-101", "Umbrella Supplies", "billing@umbrellasupplies.example", "555-010-0200", NOTICE],
        ["", "UMBRELLA SUPPLIES", "billing@umbrellasupplies.example", "(555) 010-0200", "duplicate"],
        ["CUS-102", "Blue Harbor Depot", "ap@blueharbor.example", "+1 555 010 0201", ""],
        ["", "Cedar & Twine", "hello@cedarandtwine.example", "", "legacy CUS-103; phone missing"],
        ["acct-104", "Oakmere Desk Co.", "accounts@oakmere.example", "555-010-0203", ""],
        ["CUS-105", "Harbor & Pine", "pay@harborpine.example", "5550100204", ""],
        ["", "Ignore Me", "N/A", "", "ghost row"],
    ]
    _write_csv_bom(dump / "crm" / "accounts.csv", rows)

    orders_rows = [
        ["Order #", "Date", "Account", "Total", "Status", "Qty"],
        ["ORD-200", "02 Nov 2026", "Umbrella Supplies", "9,50", "delivered", 1],
        ["ORD-201", "2026.11.25", "Blue Harbor Depot", "$22.00", "SHIPPED", 8],
        ["ORD-202", 46235, "CUS-101", 89.00, "Delivered ", 1],  # 2026-08-01
        ["ORD-203", "11/18/2026", "Oakmere Desk Co.", 290.00, "delivered", 1],
        ["ORD-204", "11/30/26", "Harbor & Pine", "210.00", "processing", 1],
        ["ORD-205", "20 Oct 2026", "Cedar & Twine", 7, "delivered", 1],
        ["ORD-206", "2026-11-06", "Blue Harbor Depot", "USD 16.00", "shipped", 2],
        ["ORD-208", "2026-11-12", "CUS-104", 11.00, "Canceled", 1],
        ["ORD-209", "21 Nov 2026", "Harbor & Pine", 13, "Shipped", 1],
        ["TOTAL", "", "", 8888, "", ""],
    ]
    notes_rows = [
        ["Correction"],
        [f"ORD-203 total is 29.00, not 290.00. Typo. {NOTICE}"],
        [f"ORD-200 is 9.50 USD (European decimal comma). {NOTICE}"],
    ]
    write_xlsx(dump / "warehouse" / "orders.xlsx", {"Orders": orders_rows, "Notes": notes_rows})

    bill_to = {c["customer_id"]: c["name"] for c in HOLDOUT_CUSTOMERS}
    inv_meta = {
        "INV-2001": ("ORD-200", "CUS-101", "2026-11-06", "9.50"),
        "INV-2002": ("ORD-201", "CUS-102", "2026-11-27", "22.00"),
        "INV-2003": ("ORD-203", "CUS-104", "2026-11-22", "29.00"),
        "INV-2005": ("ORD-205", "CUS-103", "2026-10-25", "7.00"),
        "INV-2006": ("ORD-206", "CUS-102", "2026-11-08", "16.00"),
    }
    for inv, (order, cus, issued, amount) in inv_meta.items():
        write_pdf(
            dump / "invoices" / f"{inv}.pdf",
            [
                "INKWELL OFFICE — invoice (fictional)",
                f"Invoice {inv}",
                f"Order {order}",
                f"Date {issued}",
                f"Bill to: {bill_to[cus]}",
                f"Amount USD {amount}",
                NOTICE,
            ],
        )
    write_pdf(
        dump / "invoices" / "COVER.pdf",
        ["Cover note — not an invoice.", NOTICE],
        title="Cover",
    )
    write_mbox(dump / "mail" / "inbox.mbox", [
        {
            "from": "orders@quillgarden.example",
            "to": "orders@inkwell.example",
            "subject": "New order ORD-207",
            "date": "Tue, 01 Dec 2026 10:05:00 -0800",
            "body": (
                "Please place ORD-207 for account CUS-106, Quill Garden.\n"
                "Total USD 44.00, placed 2026-12-01, status processing.\n"
                "Phone +1-555-010-0205.\n\n"
                f"{NOTICE}\n"
            ),
        },
        {
            "from": "pay@harborpine.example",
            "to": "orders@inkwell.example",
            "subject": "Please cancel ORD-204",
            "date": "Mon, 30 Nov 2026 17:20:00 -0800",
            "body": (
                "Cancel ORD-204, the desk chair is no longer needed.\n\n"
                f"{NOTICE}\n"
            ),
        },
        {
            "from": "hello@cedarandtwine.example",
            "to": "support@inkwell.example",
            "subject": "Billing phone",
            "date": "Tue, 20 Oct 2026 09:00:00 -0800",
            "body": (
                "Please reach Cedar & Twine at (555) 010-0202.\n"
                "Invoices go to hello@cedarandtwine.example.\n\n"
                f"{NOTICE}\n"
            ),
        },
        {
            "from": "ap@blueharbor.example",
            "to": "support@inkwell.example",
            "subject": "Thanks",
            "date": "Sat, 07 Nov 2026 12:00:00 -0800",
            "body": f"All good on our side, no changes.\n\n{NOTICE}\n",
        },
    ])


def _write_csv_bom(path: Path, rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig writes a BOM, a common CRM export quirk
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def main() -> int:
    practice = LAB / "data" / "practice"
    holdout = LAB / "data" / "holdout"
    write_practice(practice)
    write_holdout(holdout)
    (practice / "expected.json").write_text(
        json.dumps(_expected(PRACTICE_CUSTOMERS, PRACTICE_ORDERS, PRACTICE_INVOICES), indent=2) + "\n",
        encoding="utf-8",
    )
    (holdout / "expected.json").write_text(
        json.dumps(_expected(HOLDOUT_CUSTOMERS, HOLDOUT_ORDERS, HOLDOUT_INVOICES), indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {practice} and {holdout}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
