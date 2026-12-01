"""Turn the dump folders into raw records. Cleaning happens next."""

from __future__ import annotations

import csv
import re
from pathlib import Path

from formats.mboxutil import read_mbox
from formats.pdfutil import read_pdf_text
from formats.xlsxutil import read_xlsx


def load_dump(dump: Path) -> dict:
    dump = Path(dump)
    workbook = read_orders_workbook(dump / "warehouse" / "orders.xlsx")
    return {
        "crm": read_crm(dump / "crm" / "accounts.csv"),
        "orders": workbook,
        "invoices": read_invoices(dump / "invoices"),
        "mail": read_mail(dump / "mail" / "inbox.mbox"),
        "notes": workbook.get("notes", []),
    }


def read_crm(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return []
    header = [_norm_header(h) for h in rows[0]]
    out = []
    for row in rows[1:]:
        if not any(str(c).strip() for c in row):
            continue
        rec = {header[i]: (row[i].strip() if i < len(row) and row[i] is not None else "") for i in range(len(header))}
        out.append(rec)
    return out


def _norm_header(name: str) -> str:
    key = re.sub(r"\s+", " ", (name or "").strip()).lower()
    aliases = {
        "emial": "email",
        "e-mail": "email",
        "email address": "email",
        "account name": "name",
        "name": "name",
        "account id": "account_id",
        "id": "account_id",
        "phone": "phone",
        "notes": "notes",
    }
    return aliases.get(key, key)


def read_orders_workbook(path: Path) -> dict:
    if not path.is_file():
        return {"rows": [], "notes": []}
    sheets = read_xlsx(path)
    # Prefer a sheet whose header looks like orders; the rest is notes text.
    rows = []
    notes: list[str] = []
    for name, data in sheets.items():
        if not data:
            continue
        header = [str(c or "").strip() for c in data[0]]
        header_l = [h.lower() for h in header]
        if any(h in header_l for h in ("order #", "order id", "orderid", "order")) and any(
            "total" in h or "amount" in h for h in header_l
        ):
            keys = [_order_header(h) for h in header]
            for raw in data[1:]:
                rec = {keys[i]: (raw[i] if i < len(raw) else None) for i in range(len(keys))}
                rows.append(rec)
        else:
            for raw in data:
                text = " ".join(str(c) for c in raw if c not in (None, ""))
                if text:
                    notes.append(text)
    return {"rows": rows, "notes": notes}


def _order_header(name: str) -> str:
    key = re.sub(r"\s+", " ", (name or "").strip()).lower()
    aliases = {
        "order #": "order_id",
        "orderid": "order_id",
        "order id": "order_id",
        "order": "order_id",
        "date": "date",
        "account": "account",
        "total": "total",
        "amount": "total",
        "status": "status",
        "state": "status",
        "qty": "qty",
        "quantity": "qty",
    }
    return aliases.get(key, key)


def read_invoices(folder: Path) -> list[dict]:
    if not folder.is_dir():
        return []
    out = []
    for path in sorted(folder.glob("*.pdf")):
        text = read_pdf_text(path)
        if re.search(r"not an invoice", text, re.I):
            continue
        inv = _search(r"Invoice\s+(INV-\d{4})", text)
        order = _search(r"Order\s+(ORD-\d{3})", text)
        issued = _search(r"Date\s+(\d{4}-\d{2}-\d{2})", text)
        amount = _search(r"Amount\s+USD\s+([0-9]+(?:\.[0-9]+)?)", text)
        bill = _search(r"Bill to:\s*(.+)", text)
        if not (inv and order and issued and amount):
            continue
        out.append(
            {
                "invoice_id": inv,
                "order_id": order,
                "issued_on": issued,
                "amount_usd": float(amount),
                "bill_to": (bill or "").strip(),
                "source": path.name,
            }
        )
    return out


def read_mail(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return read_mbox(path)


def _search(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text, re.I | re.M)
    return m.group(1).strip() if m else None
