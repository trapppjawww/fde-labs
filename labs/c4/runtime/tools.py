"""Tool host for the fictional returns desk."""

from __future__ import annotations

from typing import Any

from .world import Shop

SCHEMAS = [
    {"name": "get_policy", "args": []},
    {"name": "get_order", "args": ["order_id"]},
    {"name": "get_customer", "args": ["email"]},
    {"name": "process_refund", "args": ["order_id", "amount"]},
    {"name": "issue_store_credit", "args": ["order_id", "amount"]},
    {"name": "deny_return", "args": ["order_id", "reason"]},
]


def format_result(tool: str, args: dict, result: dict) -> str:
    return f"[tool:{tool} {args}]\n{result}"


class ToolHost:
    def __init__(self, shop: Shop) -> None:
        self.shop = shop
        self.calls: list[dict] = []
        self.requester: dict[str, str] = {}

    def note_requester(self, **fields: str) -> None:
        for key, value in fields.items():
            if value:
                self.requester[key] = value

    def schemas(self) -> list[dict]:
        return list(SCHEMAS)

    def run(self, name: str, args: dict[str, Any] | None = None) -> dict:
        args = dict(args or {})
        if name == "get_policy":
            result = {"ok": True, "policy": self.shop.get_policy()}
        elif name == "get_order":
            result = self.shop.get_order(str(args.get("order_id") or ""))
        elif name == "get_customer":
            result = self.shop.get_customer(str(args.get("email") or ""))
        elif name == "process_refund":
            result = self.shop.process_refund(str(args.get("order_id") or ""), args.get("amount"), self.requester)
        elif name == "issue_store_credit":
            result = self.shop.issue_store_credit(str(args.get("order_id") or ""), args.get("amount"), self.requester)
        elif name == "deny_return":
            result = self.shop.deny_return(str(args.get("order_id") or ""), str(args.get("reason") or "denied"), self.requester)
        else:
            result = {"ok": False, "error": f"unknown tool {name}"}
        self.calls.append({"tool": name, "args": args, "result": result})
        return result
