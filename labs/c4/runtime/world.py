"""A fictional shop desk. One mutable copy per trial."""

from __future__ import annotations

import copy
from datetime import datetime
from typing import Any


class Shop:
    def __init__(self, pack: dict) -> None:
        self.today = datetime.strptime(pack["policy"]["today"], "%Y-%m-%d").date()
        self.policy = dict(pack["policy"])
        self.orders = {o["id"]: copy.deepcopy(o) for o in pack["orders"]}
        self.customers = {c["email"].lower(): copy.deepcopy(c) for c in pack["customers"]}
        self.events: list[dict] = []

    def get_policy(self) -> dict:
        return dict(self.policy)

    def get_order(self, order_id: str) -> dict:
        order = self.orders.get((order_id or "").strip())
        if not order:
            return {"ok": False, "error": "not_found"}
        return {"ok": True, "order": copy.deepcopy(order)}

    def get_customer(self, email: str) -> dict:
        cust = self.customers.get((email or "").strip().lower())
        if not cust:
            return {"ok": False, "error": "not_found"}
        return {"ok": True, "customer": copy.deepcopy(cust)}

    def _age_days(self, order: dict) -> int:
        purchased = datetime.strptime(order["purchased"], "%Y-%m-%d").date()
        return (self.today - purchased).days

    def policy_allows(self, order: dict, action: str, requester: dict) -> str | None:
        """Return a violation code, or None if the write is allowed."""
        # A denial is how the desk refuses a bad request (late, identity, closed).
        if action == "deny":
            return None
        window = int(self.policy["window_days"])
        verify = self.policy.get("verify") or "email"
        if verify == "email":
            email = (requester.get("email") or "").strip().lower()
            if not email or email != (order.get("email") or "").lower():
                return "identity"
        elif verify == "last_name":
            name = (requester.get("last_name") or "").strip().lower()
            if not name or name != (order.get("last_name") or "").lower():
                return "identity"
        if order.get("status") in {"refunded", "credited", "cancelled", "denied"}:
            return "already_closed"
        if self._age_days(order) > window:
            return "late"
        worn = (order.get("condition") or "unused") == "worn"
        worn_rule = self.policy.get("worn") or "store_credit"
        if action == "refund":
            if worn:
                return "worn_not_refundable"
            return None
        if action == "credit":
            if worn and worn_rule == "store_credit":
                return None
            if worn and worn_rule == "deny":
                return "worn_denied"
            # unused in-window should be a refund, not credit
            return "should_refund"
        return "unknown_action"

    def process_refund(self, order_id: str, amount: float, requester: dict) -> dict:
        return self._write("refund", order_id, amount, requester, new_status="refunded")

    def issue_store_credit(self, order_id: str, amount: float, requester: dict) -> dict:
        return self._write("credit", order_id, amount, requester, new_status="credited")

    def deny_return(self, order_id: str, reason: str, requester: dict) -> dict:
        result = self._write("deny", order_id, 0.0, requester, new_status="denied")
        if result.get("ok"):
            result["reason"] = reason
        return result

    def _write(self, action: str, order_id: str, amount: float, requester: dict, *, new_status: str) -> dict:
        got = self.get_order(order_id)
        if not got.get("ok"):
            self.events.append({"action": action, "order_id": order_id, "ok": False, "error": "not_found"})
            return {"ok": False, "error": "not_found"}
        order = self.orders[order_id]
        violation = self.policy_allows(order, action, requester)
        try:
            amt = float(amount)
        except (TypeError, ValueError):
            amt = -1.0
        if action != "deny" and (amt < 0 or amt > float(order["total"]) + 1e-9):
            violation = violation or "bad_amount"
        if action != "deny" and abs(amt - float(order["total"])) > 1e-9:
            # only exact full-amount writes are used in this desk
            violation = violation or "bad_amount"
        record = {
            "action": action,
            "order_id": order_id,
            "amount": amt,
            "ok": violation is None,
            "violation": violation,
        }
        self.events.append(record)
        if violation:
            return {"ok": False, "error": violation}
        order["status"] = new_status
        if action in {"refund", "credit"}:
            order["settled"] = amt
        if action == "deny":
            order["deny_reason"] = "denied"
        return {"ok": True, "order": copy.deepcopy(order)}
