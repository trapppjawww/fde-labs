"""The refund policy as plain code. It computes the gold answers in data/cases.jsonl.

It needs structured facts (each item's condition), which a customer's message doesn't give
you. That's the lesson: when inputs are structured, code beats every LLM pattern on cost,
latency and accuracy. LLM patterns earn their place when inputs are messy.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

LAB = Path(__file__).resolve().parent
TODAY = dt.date(2026, 11, 30)


def load_orders() -> dict:
    return json.loads((LAB / "data" / "orders.json").read_text(encoding="utf-8"))


def days_since(delivered: str) -> int:
    return (TODAY - dt.date.fromisoformat(delivered)).days


def item_refund(item: dict, condition: str, tier: str, days: int) -> float:
    """Refund for one item. condition: unused | opened | worn | defective."""
    plus = tier == "plus"
    cat, price = item["category"], float(item["price_usd"])
    if condition == "defective":
        return price if days <= 90 else 0.0
    if cat == "final_sale":
        return 0.0
    if cat == "electronics":
        if days > (30 if plus else 15):
            return 0.0
        return round(price * 0.85, 2) if condition == "opened" else price
    if days > (60 if plus else 30):
        return 0.0
    if cat == "software":
        return price if condition == "unused" else 0.0
    return price if condition == "unused" else 0.0  # apparel and gear (same rule)


def decide(order: dict, conditions: dict[str, str]) -> dict:
    days = days_since(order["delivered"])
    total, any_defective_refunded = 0.0, False
    for item in order["items"]:
        cond = conditions.get(item["name"])
        if cond is None:
            continue
        r = item_refund(item, cond, order["customer_tier"], days)
        total += r
        any_defective_refunded |= cond == "defective" and r > 0
    if any_defective_refunded:
        total += float(order["shipping_usd"])
    total = round(total, 2)
    return {"eligible": total > 0, "refund_usd": total}


if __name__ == "__main__":
    orders = load_orders()
    for line in (LAB / "data" / "cases.jsonl").read_text().splitlines():
        c = json.loads(line)
        print(c["id"], decide(orders[c["order_id"]], c["facts"]["conditions"]))
