"""Schema discovery: what the files actually contain, not what the README claims."""

from __future__ import annotations

import re
from collections import Counter


def infer_type(values: list) -> str:
    nonempty = [v for v in values if v not in (None, "")]
    if not nonempty:
        return "empty"
    kinds = Counter(_kind(v) for v in nonempty)
    # If a clear majority share a type, call it that; mixed otherwise.
    top, n = kinds.most_common(1)[0]
    if n / len(nonempty) >= 0.8:
        return top
    return "mixed"


def profile_table(rows: list[dict]) -> dict:
    if not rows:
        return {"rows": 0, "columns": {}}
    cols = list(rows[0].keys())
    # union of keys if later rows add some
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    out = {}
    for col in cols:
        values = [r.get(col) for r in rows]
        nonempty = [v for v in values if v not in (None, "")]
        types = sorted({_kind(v) for v in nonempty})
        odd = [v for v in nonempty if _kind(v) != infer_type(values) and infer_type(values) not in {"mixed", "empty"}]
        out[col] = {
            "inferred": infer_type(values),
            "types_seen": types,
            "nulls": sum(1 for v in values if v in (None, "")),
            "non_null": len(nonempty),
            "unique": len({_freeze(v) for v in nonempty}),
            "examples": [_preview(v) for v in nonempty[:5]],
            "odd": [_preview(v) for v in odd[:8]],
        }
    return {"rows": len(rows), "columns": out}


def profile_dump(extracted: dict) -> dict:
    crm = extracted.get("crm") or []
    orders = extracted.get("orders")
    order_rows = orders.get("rows") if isinstance(orders, dict) else (orders or [])
    return {
        "crm": profile_table(crm),
        "orders": profile_table(order_rows),
        "invoices": profile_table(extracted.get("invoices") or []),
        "mail": {"messages": len(extracted.get("mail") or [])},
        "notes": list((orders or {}).get("notes") or extracted.get("notes") or []),
        "surprises": _surprises(extracted, crm, order_rows),
    }


def _surprises(extracted, crm, order_rows) -> list[str]:
    out = []
    if crm and "email" not in crm[0] and "emial" in {k.lower() for k in crm[0]}:
        out.append("CRM header typo: emial instead of email")
    if any("emial" in {k.lower() for k in (r.keys() if False else [])} for r in crm):
        pass
    # after extract, headers are already normalized; look at raw values
    dates = [r.get("date") for r in order_rows]
    kinds = sorted({_kind(v) for v in dates if v not in (None, "")})
    if len(kinds) > 1:
        out.append("order dates use more than one format: " + ", ".join(kinds))
    if any(str(r.get("order_id") or "").upper() == "TOTAL" for r in order_rows):
        out.append("orders sheet has a TOTAL footer row that is not an order")
    notes = (extracted.get("orders") or {}).get("notes") if isinstance(extracted.get("orders"), dict) else extracted.get("notes")
    if notes:
        out.append("a Notes sheet has corrections the main sheet does not")
    return out


def _kind(value) -> str:
    if isinstance(value, bool):
        return "string"
    if isinstance(value, (int, float)):
        if isinstance(value, (int, float)) and not isinstance(value, bool) and 20000 <= float(value) <= 80000:
            return "excel_serial"
        return "number"
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text) or re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", text):
        return "date"
    if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{2,4}", text):
        return "date"
    if re.fullmatch(r"\d{1,2}\s+[A-Za-z]+\s+\d{4}", text):
        return "date"
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", text):
        return "email"
    if re.search(r"\d", text) and re.search(r"[$]|USD|,|\.", text) and re.fullmatch(r"[\d $USD.,]+", text, re.I):
        return "money"
    if re.fullmatch(r"\+?1?[\d \-()]{10,}", text) and "555" in re.sub(r"\D", "", text):
        return "phone"
    return "string"


def _freeze(v) -> str:
    return repr(v)


def _preview(v):
    if isinstance(v, (int, float, str)) and not isinstance(v, bool):
        return v
    return str(v)
