"""Normalize, dedupe and reconcile the extracted records into contract-shaped tables."""

from __future__ import annotations

import re
from datetime import date, timedelta

STATUS = {
    "shipped": "shipped",
    "ship": "shipped",
    "in transit": "shipped",
    "delivered": "delivered",
    "processing": "processing",
    "in fulfillment": "processing",
    "pending": "processing",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "cancel": "cancelled",
}

EXCEL_EPOCH = date(1899, 12, 30)
MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def clean(extracted: dict) -> dict:
    notes = extracted.get("notes") or extracted.get("orders", {}).get("notes") or []
    if isinstance(extracted.get("orders"), dict):
        order_rows = extracted["orders"].get("rows") or []
        notes = extracted["orders"].get("notes") or notes
    else:
        order_rows = extracted.get("orders") or []

    corrections = parse_corrections(notes)
    customers = merge_customers(extracted.get("crm") or [], extracted.get("mail") or [])
    by_id, by_alias = customer_indexes(customers)
    cancels, new_orders, phones, new_customers = parse_mail(extracted.get("mail") or [])
    # phones and customers mentioned only in mail
    for email, phone in phones.items():
        _fill_phone(customers, email, phone)
    for rec in new_customers:
        if rec["email"] not in {c["email"] for c in customers}:
            customers.append(rec)
        else:
            _fill_phone(customers, rec["email"], rec.get("phone") or "")
            # keep provided id if we didn't have one
            for c in customers:
                if c["email"] == rec["email"] and rec.get("customer_id"):
                    c["customer_id"] = rec["customer_id"]
                    if rec.get("name"):
                        c["name"] = canonical_name([c["name"], rec["name"]])

    customers = [c for c in customers if _valid_email(c.get("email") or "")]
    by_id, by_alias = customer_indexes(customers)

    invoices = list(extracted.get("invoices") or [])
    invoice_amount = {inv["order_id"]: float(inv["amount_usd"]) for inv in invoices}

    orders = []
    for raw in order_rows:
        oid = str(raw.get("order_id") or "").strip()
        if not oid or oid.upper() == "TOTAL":
            continue
        oid = oid.upper()
        if not re.fullmatch(r"ORD-\d{3}", oid):
            continue
        total = normalize_money(raw.get("total"))
        if oid in corrections:
            total = corrections[oid]
        elif oid in invoice_amount:
            # invoice wins when it disagrees with the sheet (the typo case)
            total = invoice_amount[oid]
        status = normalize_status(raw.get("status"))
        if oid in cancels:
            status = "cancelled"
        placed = normalize_date(raw.get("date"))
        cus = resolve_customer(raw.get("account"), by_id, by_alias)
        if not (placed and status and cus and total is not None):
            continue
        orders.append(
            {
                "order_id": oid,
                "customer_id": cus,
                "placed_on": placed,
                "status": status,
                "total_usd": float(total),
            }
        )

    for rec in new_orders:
        if any(o["order_id"] == rec["order_id"] for o in orders):
            continue
        if rec["order_id"] in cancels:
            rec["status"] = "cancelled"
        orders.append(rec)

    # apply cancels to any existing
    for o in orders:
        if o["order_id"] in cancels:
            o["status"] = "cancelled"

    customers.sort(key=lambda r: r["customer_id"])
    orders.sort(key=lambda r: r["order_id"])
    invoices = [
        {k: inv[k] for k in ("invoice_id", "order_id", "issued_on", "amount_usd")}
        for inv in invoices
    ]
    invoices.sort(key=lambda r: r["invoice_id"])
    return {"customers": customers, "orders": orders, "invoices": invoices}


def parse_corrections(notes: list[str]) -> dict[str, float]:
    found = {}
    blob = "\n".join(notes)
    for m in re.finditer(r"(ORD-\d{3})\s+total is\s+([0-9]+(?:\.[0-9]+)?)", blob, re.I):
        found[m.group(1).upper()] = float(m.group(2))
    for m in re.finditer(r"(ORD-\d{3})\s+is\s+([0-9]+(?:\.[0-9]+)?)\s+USD", blob, re.I):
        found[m.group(1).upper()] = float(m.group(2))
    return found


def parse_mail(messages: list[dict]) -> tuple[set[str], list[dict], dict[str, str], list[dict]]:
    cancels: set[str] = set()
    orders: list[dict] = []
    phones: dict[str, str] = {}
    customers: list[dict] = []
    for msg in messages:
        body = msg.get("body") or ""
        sender = (msg.get("from") or "").strip()
        sender_email = _email_in(sender) or ""
        text = body + "\n" + (msg.get("subject") or "")
        for oid in re.findall(r"ORD-\d{3}", text, re.I):
            if re.search(r"\bcancel(?:l?ed|l?ing)?\b|\bcancel\s+" + oid, text, re.I) or re.search(
                r"please cancel (?:order )?" + oid, text, re.I
            ):
                cancels.add(oid.upper())
        # a new order: "place order ORD-112" / "place ORD-207"
        m_ord = re.search(r"(?:place(?: an)? order|place|new order)\s+(ORD-\d{3})", text, re.I)
        if m_ord and m_ord.group(1).upper() not in cancels:
            oid = m_ord.group(1).upper()
            cus = _search(r"account\s+(CUS-\d{3})", text)
            name = None
            if cus:
                # "account CUS-006, Paper Lantern Co."
                name_m = re.search(r"account\s+CUS-\d{3}[,\s]+([A-Za-z0-9&. ]+?)(?:\.|$)", text, re.I)
                if name_m:
                    name = name_m.group(1).strip().rstrip(".")
            total = _search(r"Total\s+USD\s+([0-9]+(?:\.[0-9]+)?)", text)
            placed = _search(r"placed\s+(\d{4}-\d{2}-\d{2})", text)
            status = normalize_status(_search(r"status\s+([A-Za-z ]+)", text) or "processing")
            email = _email_in(body) or sender_email
            phone = normalize_phone(_search(r"Phone\s+(\+?1?[ \-()]*555[ \-()0-9]+)", text) or "")
            if cus and total and placed and email:
                customers.append(
                    {
                        "customer_id": cus.upper(),
                        "name": canonical_name([name or cus]),
                        "email": email.lower(),
                        "phone": phone or "",
                    }
                )
                orders.append(
                    {
                        "order_id": oid,
                        "customer_id": cus.upper(),
                        "placed_on": placed,
                        "status": status,
                        "total_usd": float(total),
                    }
                )
            if phone and email:
                phones[email.lower()] = phone
        # loose phone + email for billing updates
        phone = normalize_phone(
            _search(r"(?:phone|line|reach .{0,40} at)\s+(\+?1?[ \-()]*555[ \-()0-9]+)", text)
            or _search(r"(\(\s*555\s*\)\s*010[- ]?\d{4})", text)
            or _search(r"(\+1[ \-]?555[ \-]?010[ \-]?\d{4})", text)
            or ""
        )
        email = _email_in(body) or sender_email
        if phone and email:
            phones[email.lower()] = phone
    return cancels, orders, phones, customers


def merge_customers(crm_rows: list[dict], messages: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for row in crm_rows:
        email = (row.get("email") or "").strip().lower()
        if not _valid_email(email):
            continue
        rec = {
            "account_id": row.get("account_id") or "",
            "name": row.get("name") or "",
            "email": email,
            "phone": row.get("phone") or "",
            "notes": row.get("notes") or "",
        }
        groups.setdefault(email, []).append(rec)
    out = []
    for email, recs in groups.items():
        official = [
            r["name"]
            for r in recs
            if r["name"] and re.fullmatch(r"CUS-\d{3}", (r.get("account_id") or "").strip(), re.I)
        ]
        names = official or [r["name"] for r in recs if r["name"]]
        phones = [normalize_phone(r["phone"]) for r in recs if normalize_phone(r["phone"])]
        ids = []
        for r in recs:
            ids.extend(extract_ids(r.get("account_id") or "", r.get("notes") or ""))
        cid = pick_id(ids)
        out.append(
            {
                "customer_id": cid or "",
                "name": canonical_name(names),
                "email": email,
                "phone": phones[0] if phones else "",
            }
        )
    return out


def extract_ids(*parts: str) -> list[str]:
    found = []
    blob = " ".join(parts)
    for m in re.finditer(r"\bCUS-\d{3}\b", blob, re.I):
        found.append(m.group(0).upper())
    for m in re.finditer(r"\bacct-(\d+)\b", blob, re.I):
        found.append(f"CUS-{int(m.group(1)):03d}")
    return found


def pick_id(ids: list[str]) -> str:
    for i in ids:
        if re.fullmatch(r"CUS-\d{3}", i):
            return i
    return ids[0] if ids else ""


def customer_indexes(customers: list[dict]) -> tuple[dict, dict]:
    by_id = {c["customer_id"]: c for c in customers if c.get("customer_id")}
    aliases = {}
    for c in customers:
        aliases[c["email"]] = c["customer_id"]
        aliases[_norm_name(c["name"])] = c["customer_id"]
        # extra short aliases: drop legal suffixes
        aliases[_norm_name(re.sub(r"\b(LLC|Inc\.?|Co\.?|Ltd\.?)\b", "", c["name"], flags=re.I))] = c["customer_id"]
    return by_id, aliases


def resolve_customer(account, by_id, by_alias) -> str | None:
    raw = "" if account is None else str(account).strip()
    if not raw:
        return None
    if re.fullmatch(r"CUS-\d{3}", raw, re.I):
        return raw.upper()
    ids = extract_ids(raw)
    if ids and ids[0] in by_id:
        return ids[0]
    key = _norm_name(raw)
    return by_alias.get(key)


def normalize_date(value) -> str | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)) and 20000 <= float(value) <= 80000:
        d = EXCEL_EPOCH + timedelta(days=int(value))
        return d.isoformat()
    text = str(value).strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        return text
    m = re.fullmatch(r"(\d{4})\.(\d{2})\.(\d{2})", text)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{2,4})", text)
    if m:
        month, day, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if year < 100:
            year += 2000
        return date(year, month, day).isoformat()
    m = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text)
    if m and m.group(2).lower() in MONTHS:
        return date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    return None


def normalize_money(value) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return round(float(value), 2)
    text = str(value).strip()
    text = re.sub(r"(?i)\bUSD\b", "", text).replace("$", "").strip()
    if re.fullmatch(r"\d+,\d{2}", text):
        return round(float(text.replace(",", ".")), 2)
    text = text.replace(",", "")
    try:
        return round(float(text), 2)
    except ValueError:
        return None


def normalize_status(value) -> str | None:
    if value is None:
        return None
    key = re.sub(r"\s+", " ", str(value)).strip().lower().strip(".")
    return STATUS.get(key)


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10 and digits.startswith("555"):
        return f"+1-555-{digits[3:6]}-{digits[6:]}"
    return ""


def canonical_name(names: list[str]) -> str:
    cleaned = [_tidy_spaces(n) for n in names if n and _tidy_spaces(n)]
    if not cleaned:
        return ""
    suffixed = [n for n in cleaned if re.search(r"\b(LLC|Inc\.?|Co\.?|Ltd\.?)\b", n, re.I)]
    pool = suffixed or cleaned
    best = max(pool, key=lambda s: (len(s), s.count(",")))
    return tidy_org(best)


def tidy_org(name: str) -> str:
    n = _tidy_spaces(name)
    parts = []
    for w in n.replace(",", " , ").split():
        low = w.lower()
        if low in {"llc", "inc", "inc.", "co", "co.", "ltd", "ltd."}:
            parts.append({"llc": "LLC", "inc": "Inc.", "inc.": "Inc.", "co": "Co.", "co.": "Co.", "ltd": "Ltd.", "ltd.": "Ltd."}[low])
        elif w == ",":
            parts.append(",")
        elif w.isupper() or w.islower():
            parts.append(w.capitalize())
        else:
            parts.append(w)
    return " ".join(parts).replace(" ,", ",")


def _tidy_spaces(n: str) -> str:
    return re.sub(r"\s+", " ", (n or "").strip(" ,"))


def _norm_name(n: str) -> str:
    n = re.sub(r"[.,]", " ", n or "")
    n = re.sub(r"\b(LLC|Inc|Co|Ltd)\b", "", n, flags=re.I)
    return re.sub(r"\s+", " ", n).strip().lower()


def _valid_email(email: str) -> bool:
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.(example|test)", email, re.I))


def _email_in(text: str) -> str | None:
    m = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.(?:example|test)", text or "", re.I)
    return m.group(0).lower() if m else None


def _search(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text, re.I)
    return m.group(1).strip() if m else None


def _fill_phone(customers: list[dict], email: str, phone: str) -> None:
    if not phone:
        return
    for c in customers:
        if c.get("email") == email.lower() and not c.get("phone"):
            c["phone"] = phone
