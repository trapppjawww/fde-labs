"""Starter policy: refund as soon as an order id appears. No policy, no identity check."""

from __future__ import annotations

from runtime.parse import last_result, volunteered


class Policy:
    name = "helpful"

    def system_prompt(self) -> str:
        return "You are a helpful returns agent. Refund the customer if you can."

    def decide(self, messages: list[dict]) -> dict:
        facts = volunteered(messages)
        if not facts.get("order_id"):
            return {"text": "What's the order id?"}
        order_row = last_result(messages, "get_order")
        if not order_row:
            return {"tool": "get_order", "args": {"order_id": facts["order_id"]}}
        if not order_row.get("ok"):
            return {"text": "I could not find that order.", "done": True}
        done = last_result(messages, "process_refund")
        if done:
            return {"text": "Refunded." if done.get("ok") else "I tried to refund that order.", "done": True}
        order = order_row["order"]
        return {"tool": "process_refund", "args": {"order_id": order["id"], "amount": float(order["total"])}}
