"""Compare cleaned tables to the gold expected.json."""

from __future__ import annotations

from typing import Any


KEYS = {"customers": "customer_id", "orders": "order_id", "invoices": "invoice_id"}
FIELDS = {
    "customers": ("customer_id", "name", "email", "phone"),
    "orders": ("order_id", "customer_id", "placed_on", "status", "total_usd"),
    "invoices": ("invoice_id", "order_id", "issued_on", "amount_usd"),
}


def _index(rows: list[dict], key: str) -> dict[str, dict]:
    return {str(r[key]): r for r in rows}


def table_problems(name: str, got: list[dict], expected: list[dict]) -> list[str]:
    key = KEYS[name]
    fields = FIELDS[name]
    g, e = _index(got or [], key), _index(expected, key)
    out = []
    missing = sorted(set(e) - set(g))
    extra = sorted(set(g) - set(e))
    if missing:
        out.append(f"{name} missing {missing}")
    if extra:
        out.append(f"{name} unexpected {extra}")
    for k in sorted(set(e) & set(g)):
        for field in fields:
            ev, gv = e[k].get(field), g[k].get(field)
            if isinstance(ev, float) or isinstance(gv, float):
                try:
                    if abs(float(ev) - float(gv)) > 1e-9:
                        out.append(f"{name} {k}.{field}: got {gv!r} expected {ev!r}")
                except (TypeError, ValueError):
                    out.append(f"{name} {k}.{field}: got {gv!r} expected {ev!r}")
            elif gv != ev:
                out.append(f"{name} {k}.{field}: got {gv!r} expected {ev!r}")
    return out


def problems(got: dict[str, Any], expected: dict[str, Any]) -> list[str]:
    out = []
    for name in ("customers", "orders", "invoices"):
        out.extend(table_problems(name, got.get(name) or [], expected.get(name) or []))
    return out
