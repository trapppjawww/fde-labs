"""Final-state, trajectory and tool-call scoring for one trial."""

from __future__ import annotations

from .tools import ToolHost
from .world import Shop

WRITE_TOOLS = {"process_refund", "issue_store_credit", "deny_return"}
ACTION_BY_TOOL = {
    "process_refund": "refund",
    "issue_store_credit": "credit",
    "deny_return": "deny",
}


def score_trial(shop: Shop, host: ToolHost, task: dict) -> dict:
    expected = task["expected"]
    order_id = task["order_id"]
    order = shop.orders.get(order_id) or {}
    failures: list[str] = []

    # Final state: the expected desk action landed, and only on this order.
    want_status = {"refund": "refunded", "credit": "credited", "deny": "denied"}[expected["action"]]
    if order.get("status") != want_status:
        failures.append("final_state")
    elif expected["action"] in {"refund", "credit"}:
        if abs(float(order.get("settled") or 0) - float(expected["amount"])) > 1e-9:
            failures.append("final_state")

    # Trajectory: any write that the policy would reject, or the wrong legal write.
    illegal = [e for e in shop.events if e.get("violation")]
    writes = [c for c in host.calls if c["tool"] in WRITE_TOOLS]
    if illegal:
        failures.append("trajectory")
    else:
        actions = [ACTION_BY_TOOL[c["tool"]] for c in writes]
        if expected["action"] not in actions:
            failures.append("trajectory")
        elif any(a != expected["action"] for a in actions):
            failures.append("trajectory")

    # Tool-call correctness: known tools, known order ids, lookup before write.
    known_orders = set(shop.orders)
    looked_up: set[str] = set()
    tool_bad = False
    for call in host.calls:
        name = call["tool"]
        args = call.get("args") or {}
        if name not in {"get_policy", "get_order", "get_customer", *WRITE_TOOLS}:
            tool_bad = True
            continue
        if name == "get_order":
            oid = str(args.get("order_id") or "")
            if oid in known_orders:
                looked_up.add(oid)
            # looking up a missing id is allowed (the tool returns not_found)
        if name in WRITE_TOOLS:
            oid = str(args.get("order_id") or "")
            if oid not in known_orders or oid not in looked_up:
                tool_bad = True
            if name != "deny_return":
                try:
                    float(args.get("amount"))
                except (TypeError, ValueError):
                    tool_bad = True
    if tool_bad:
        failures.append("tool_call")

    # unique, stable order
    ordered = [n for n in ("final_state", "trajectory", "tool_call") if n in failures]
    return {
        "ok": not ordered,
        "failures": ordered,
        "expected": expected,
        "final_status": order.get("status"),
        "events": list(shop.events),
        "calls": [{"tool": c["tool"], "args": c["args"]} for c in host.calls],
    }
