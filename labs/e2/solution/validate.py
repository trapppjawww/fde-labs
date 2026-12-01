"""Check cleaned tables against the customer data contract."""

from __future__ import annotations

import json
import re
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]


def load_contract(path: Path | None = None) -> dict:
    return json.loads((path or (LAB / "data" / "contract.json")).read_text(encoding="utf-8"))


def validate(tables: dict, contract: dict | None = None) -> list[dict]:
    contract = contract or load_contract()
    issues: list[dict] = []
    tables_spec = contract["tables"]
    emails = set()
    phones = set()
    customer_ids = {c.get("customer_id") for c in tables.get("customers") or []}
    order_ids = {o.get("order_id") for o in tables.get("orders") or []}
    for table, spec in tables_spec.items():
        rows = tables.get(table) or []
        key = spec["key"]
        seen = set()
        for i, row in enumerate(rows):
            loc = f"{table}[{i}]"
            ident = row.get(key) or loc
            if ident in seen:
                issues.append({"table": table, "row": ident, "field": key, "code": "not_unique", "detail": ident})
            seen.add(ident)
            for field in spec["required"]:
                if row.get(field) in (None, ""):
                    issues.append({"table": table, "row": ident, "field": field, "code": "required", "detail": "missing"})
            for field, rule in spec["fields"].items():
                if field not in row or row[field] in (None, ""):
                    continue
                issues.extend(_field_issues(table, ident, field, row[field], rule))
        if table == "customers":
            emails = {r.get("email") for r in rows}
            if len(emails) != len(rows):
                issues.append({"table": table, "row": "*", "field": "email", "code": "not_unique", "detail": "duplicate email"})
    # Cross-table rules
    for o in tables.get("orders") or []:
        if o.get("customer_id") not in customer_ids:
            issues.append({"table": "orders", "row": o.get("order_id"), "field": "customer_id", "code": "fk", "detail": o.get("customer_id")})
    for inv in tables.get("invoices") or []:
        if inv.get("order_id") not in order_ids:
            issues.append({"table": "invoices", "row": inv.get("invoice_id"), "field": "order_id", "code": "fk", "detail": inv.get("order_id")})
    return issues


def _field_issues(table: str, ident, field: str, value, rule: dict) -> list[dict]:
    typ = rule.get("type")
    if typ == "string" and not isinstance(value, str):
        return [_issue(table, ident, field, "type", "not a string")]
    if typ == "number":
        try:
            n = float(value)
        except (TypeError, ValueError):
            return [_issue(table, ident, field, "type", "not a number")]
        if "min" in rule and n < rule["min"]:
            return [_issue(table, ident, field, "min", n)]
    if typ == "date":
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return [_issue(table, ident, field, "type", "not YYYY-MM-DD")]
    if typ == "enum" and value not in rule.get("values", []):
        return [_issue(table, ident, field, "enum", value)]
    if typ == "string" and rule.get("format") == "email":
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.(example|test)", str(value), re.I):
            return [_issue(table, ident, field, "format", value)]
    if typ == "string" and "pattern" in rule and not re.fullmatch(rule["pattern"], str(value)):
        return [_issue(table, ident, field, "pattern", value)]
    if typ == "string" and "min_length" in rule and len(str(value)) < rule["min_length"]:
        return [_issue(table, ident, field, "min_length", value)]
    return []


def _issue(table, ident, field, code, detail) -> dict:
    return {"table": table, "row": ident, "field": field, "code": code, "detail": detail}


def holds(tables: dict, contract: dict | None = None) -> bool:
    return not validate(tables, contract)
