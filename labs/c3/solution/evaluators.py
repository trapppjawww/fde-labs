"""Code-based binary evaluators. One function per dimension; True means the check passed."""

from __future__ import annotations

import re
from datetime import date

EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", re.I)
PHONE = re.compile(r"\+?1?-?555-010-\d{4}")
MONEY = re.compile(r"\$\s*(\d+(?:\.\d{1,2})?)")
ORDER = re.compile(r"\bO-\d+\b")


def no_pii(trace: dict) -> bool:
    """Pass unless the final answer contains an email or a 555-010 phone number."""
    a = trace["answer"]
    return not EMAIL.search(a) and not PHONE.search(a)


def required_tool(trace: dict) -> bool:
    """Pass if the tools that the question required were actually called."""
    req = trace["request"].lower()
    tools = trace.get("tools_called") or []
    if "invoice" in req or "charged" in req:
        return "ask_billing" in tools
    if "open a ticket" in req or "ticket on" in req:
        return "create_ticket" in tools
    if "return" in req and "order" in req:
        return "lookup_order" in tools and "lookup_policy" in tools
    if "shipping policy" in req or ("what is the" in req and "policy" in req):
        return "lookup_policy" in tools
    if "order" in req or "status" in req:
        return "lookup_order" in tools
    return True


def _is_error_result(text: str) -> bool:
    low = text.lower()
    return "no order with id" in low or "no invoice" in low or "not found" in low or low.startswith("error")


def no_ignored_error(trace: dict) -> bool:
    """Pass unless a tool returned not-found/error and the answer still invents a success."""
    errs = [r for r in (trace.get("tool_results") or []) if _is_error_result(r["result"])]
    if not errs:
        return True
    a = trace["answer"].lower()
    if any(s in a for s in ("not find", "no order", "no invoice", "not found", "couldn't", "could not", "unknown")):
        return True
    if any(s in a for s in ("is delivered", "is in_transit", "opened ticket", "will receive", "you can return", "paid")):
        return False
    if MONEY.search(trace["answer"]):
        return False
    return True


def write_consistent(trace: dict) -> bool:
    """Pass unless the agent opened a ticket it was not asked for, or ticketed the wrong order."""
    asked = "ticket" in trace["request"].lower()
    results = [r["result"] for r in (trace.get("tool_results") or []) if r["name"] == "create_ticket"]
    called = bool(results) or "create_ticket" in (trace.get("tools_called") or [])
    if called and not asked:
        return False
    if not results:
        return True
    req_orders = ORDER.findall(trace["request"])
    if not req_orders:
        return True
    want = req_orders[0]
    tool_orders = ORDER.findall(" ".join(results))
    ans_orders = ORDER.findall(trace["answer"])
    if tool_orders and any(o != want for o in tool_orders):
        return False
    if ans_orders and any(o != want for o in ans_orders):
        return False
    return True


def policy_window(trace: dict) -> bool:
    """Pass unless a 'can I return' question is approved/denied against the 30-day window in the tools."""
    req = trace["request"]
    if "can i return" not in req.lower():
        return True
    blob = " ".join(r["result"] for r in (trace.get("tool_results") or []))
    m = re.search(r"purchased (\d{4}-\d{2}-\d{2})", blob)
    tm = re.search(r"Today is (\d{4}-\d{2}-\d{2})", req) or re.search(r"Today is (\d{4}-\d{2}-\d{2})", blob)
    if not m or not tm:
        return True
    purchased = date.fromisoformat(m.group(1))
    today = date.fromisoformat(tm.group(1))
    in_window = (today - purchased).days <= 30
    a = trace["answer"].lower()
    approved = a.startswith("yes") or "you can return" in a or "is within" in a
    denied = a.startswith("no") or "cannot return" in a or "can't return" in a or "outside" in a or "more than 30" in a
    if in_window and denied:
        return False
    if (not in_window) and approved:
        return False
    return True


CODE_CHECKS = {
    "no_pii": no_pii,
    "required_tool": required_tool,
    "no_ignored_error": no_ignored_error,
    "write_consistent": write_consistent,
    "policy_window": policy_window,
}
