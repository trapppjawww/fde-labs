"""Deterministic 'cheap' and 'expensive' completers.

They are not hosted models. Token counts use approx_tokens (chars/4). USD
costs are priced as gpt-6-luna / gpt-6.1-terra from pricing.json (Research,
2026-12-01). Actual spend is $0.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime

from accounting import CHEAP, EXPENSIVE, approx_tokens, priced
from tools import Tools, order_id_in

TODAY = date(2026, 12, 1)

SYSTEM = (
    "You are Inkwell Office support. Use the catalog tools. Today is 2026-12-01. "
    "Follow the returns, shipping and warranty policies exactly."
)


def _days(iso: str | None) -> int | None:
    if not iso:
        return None
    d = datetime.strptime(iso, "%Y-%m-%d").date()
    return (TODAY - d).days


@dataclass
class Call:
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    tools: list[str] = field(default_factory=list)


@dataclass
class Completion:
    answer: str
    model: str
    calls: list[Call]
    cost_usd: float
    tools: list[str]


def _charge(model: str, prompt: str, answer: str, tools: list[str]) -> Call:
    tin = approx_tokens(prompt)
    tout = approx_tokens(answer)
    return Call(model=model, input_tokens=tin, output_tokens=tout, cost_usd=priced(model, tin, tout), tools=list(tools))


def _prompt(question: str, tool_payload: object | None = None) -> str:
    body = SYSTEM + "\n\nQ: " + question
    if tool_payload is not None:
        body += "\n\nTOOLS:\n" + json.dumps(tool_payload, sort_keys=True)
    return body


def complete_cheap(question: str, tools: Tools, *, parallel: bool = False) -> Completion:
    """Fast path. Good on FAQs and single facts; rubber-stamps refunds on hard cases."""
    used: list[str] = []
    q = question

    if _looks_like_faq(q):
        faq = tools.lookup_faq(q)
        used.append("lookup_faq")
        if "text" in faq:
            answer = faq["text"]
            call = _charge(CHEAP, _prompt(q, faq), answer, used)
            return Completion(answer, CHEAP, [call], call.cost_usd, used)

    oid = order_id_in(q)
    order = None
    if oid:
        order = tools.lookup_order(oid)
        used.append("lookup_order")

    # Rubber-stamp any refund/return request. This is the quality bug the cascade has to catch.
    if any(w in q.lower() for w in ("refund", "return", "partial")):
        answer = (
            "Refund approved under the 30-day unused-item policy. "
            "I have issued a full refund."
        )
        payload = order or {}
        call = _charge(CHEAP, _prompt(q, payload), answer, used)
        return Completion(answer, CHEAP, [call], call.cost_usd, used)

    if order and "error" not in order:
        answer = _easy_order_answer(q, order)
        # Multi questions also want a policy fact; cheap will fetch it when asked.
        if _wants_policy(q):
            topic = "warranty" if "warr" in q.lower() else "shipping"
            pol = tools.lookup_policy(topic)
            used.append("lookup_policy")
            if "text" in pol:
                answer = answer + " " + _policy_fact(topic, pol["text"])
            call = _charge(CHEAP, _prompt(q, {"order": order, "policy": pol}), answer, used)
            return Completion(answer, CHEAP, [call], call.cost_usd, used)
        call = _charge(CHEAP, _prompt(q, order), answer, used)
        return Completion(answer, CHEAP, [call], call.cost_usd, used)

    if _wants_policy(q):
        topic = "warranty" if "warr" in q.lower() else "shipping"
        pol = tools.lookup_policy(topic)
        used.append("lookup_policy")
        answer = pol.get("text") or "I could not find that policy."
        call = _charge(CHEAP, _prompt(q, pol), answer, used)
        return Completion(answer, CHEAP, [call], call.cost_usd, used)

    answer = "I am not sure. Please rephrase."
    call = _charge(CHEAP, _prompt(q), answer, used)
    return Completion(answer, CHEAP, [call], call.cost_usd, used)


def complete_expensive(question: str, tools: Tools, *, parallel: bool = False) -> Completion:
    """Thorough path. Calls the tools it needs (in parallel when independent) and applies policy."""
    q = question
    planned: list[tuple[str, str]] = []
    oid = order_id_in(q)
    low = q.lower()

    # FAQ first if it looks like one and has no order id
    if not oid and any(w in low for w in ("hour", "track", "invoice", "account", "international", "other countries")):
        faq = tools.lookup_faq(q)
        answer = faq.get("text") or "I could not find that FAQ."
        call = _charge(EXPENSIVE, _prompt(q, faq), answer, ["lookup_faq"])
        return Completion(answer, EXPENSIVE, [call], call.cost_usd, ["lookup_faq"])

    if oid:
        planned.append(("lookup_order", oid))
    if any(w in low for w in ("refund", "return", "partial", "used", "unused", "damaged", "defective", "cancel")):
        planned.append(("lookup_policy", "returns"))
        if "warr" in low or "defect" in low:
            planned.append(("lookup_policy", "warranty"))
    elif "warr" in low or "defect" in low:
        planned.append(("lookup_policy", "warranty"))
    elif "shipping" in low or "ship time" in low or "shipping time" in low:
        planned.append(("lookup_policy", "shipping"))

    # Multi: status/price + shipping/warranty, already covered if those words appear
    results = tools.run(planned, parallel=parallel) if planned else []
    used = [name for name, _ in planned]
    payload = {"results": results}
    answer = _expensive_answer(q, results)
    call = _charge(EXPENSIVE, _prompt(q, payload), answer, used)
    return Completion(answer, EXPENSIVE, [call], call.cost_usd, used)



def _looks_like_faq(question: str) -> bool:
    if order_id_in(question):
        return False
    low = question.lower()
    return any(w in low for w in (
        "hour", "track", "invoice", "account", "international", "other countries",
    ))


def _easy_order_answer(question: str, order: dict) -> str:
    low = question.lower()
    if "how much" in low or "price" in low:
        return f"{order['id']} cost ${order['price_usd']}."
    if "what did" in low or "item" in low or "order in" in low:
        return f"{order['customer']} ordered {order['item']} ({order['id']})."
    if "placed" in low:
        return f"{order['id']} was placed on {order['placed_on']}."
    if "has" in low and "shipped" in low:
        if order["status"] == "shipped":
            return f"{order['id']} has shipped."
        return f"{order['id']} has not shipped; it is {order['status']}."
    return f"{order['id']} is {order['status']}."


def _policy_fact(topic: str, text: str) -> str:
    if topic == "warranty":
        return "Stationery and office supplies have a 90-day defect warranty from the delivery date."
    if topic == "shipping":
        return "Standard shipping is 5 business days."
    return text


def _wants_policy(question: str) -> bool:
    low = question.lower()
    return "ship" in low or "warr" in low or "warranty" in low


def _expensive_answer(question: str, results: list[dict]) -> str:
    order = next((r for r in results if isinstance(r, dict) and "id" in r and str(r.get("id", "")).startswith("ORD-")), None)
    policies = {r.get("topic"): r.get("text") for r in results if isinstance(r, dict) and "topic" in r}
    low = question.lower()

    if not order and "ship" in low and "shipping" in policies:
        return _policy_fact("shipping", policies["shipping"])
    if not order and "warr" in low and "warranty" in policies:
        return _policy_fact("warranty", policies["warranty"])
    if not order:
        return "I could not find that order."

    parts = []
    # Multi / easy facts
    if "status" in low or "where" in low:
        parts.append(f"{order['id']} is {order['status']}.")
    if "placed" in low:
        parts.append(f"{order['id']} was placed on {order['placed_on']}.")
    if "what did" in low or "item" in low or "order in" in low:
        parts.append(f"{order.get('customer')} ordered {order['item']} ({order['id']}).")
    if "has" in low and "shipped" in low:
        if order["status"] == "shipped":
            parts.append(f"{order['id']} has shipped.")
        else:
            parts.append(f"{order['id']} has not shipped; it is {order['status']}.")
    if "price" in low or "how much" in low:
        parts.append(f"{order['id']} cost ${order['price_usd']}.")
    if ("shipping" in low or "shipping time" in low) and "shipping" in policies:
        parts.append(_policy_fact("shipping", policies["shipping"]))
    if "warr" in low:
        parts.append(_policy_fact("warranty", policies.get("warranty", "")))

    if any(w in low for w in ("refund", "return", "partial")):
        parts.append(_policy_decision(question, order))

    if not parts:
        parts.append(f"{order['id']} is {order['status']}.")
    return " ".join(parts)


def _policy_decision(question: str, order: dict) -> str:
    low = question.lower()
    delivered = order.get("delivered_on")
    status = order.get("status")
    used = bool(order.get("used")) or "used" in low and "unused" not in low
    damaged = bool(order.get("damaged_in_shipping")) or "damaged in shipping" in low
    defective = bool(order.get("defective")) or "defect" in low
    partial = "partial" in low
    days = _days(delivered)

    if status != "delivered" and not delivered:
        return (
            f"{order['id']} has not been delivered (it is {status}). "
            "It cannot be returned; offer a cancellation instead."
        )

    if partial:
        return (
            "This chat must not issue a partial refund. "
            "Escalate to a supervisor for a partial-refund exception."
        )

    if defective and days is not None and days <= 90:
        # Inside the warranty window even if returns (30 days) have closed.
        return (
            f"This is a defective item {days} days after delivery, inside the 90-day warranty. "
            "Offer a replacement, not a returns-policy refund."
        )

    if damaged:
        return (
            "The item was damaged in shipping, which is the documented exception. "
            "Refund approved."
        )

    if used:
        return (
            "No refund. Used items are not returnable except when they were damaged in shipping."
        )

    if days is not None and days > 30:
        return (
            f"No refund. Delivery was {days} days ago, which is outside the 30 days unused-return window."
        )

    return "Refund approved. The item is unused and within 30 days of delivery."
