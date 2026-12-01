"""The working assistant: look up an order and draft a one-line status reply.

This package is frozen by change control. To run it somewhere else, pass an
Environment that points at the local model and whatever lookup the site has.
Do not fork this file per customer.
"""

from __future__ import annotations

import json

from dataclasses import dataclass

from .lookup import LookupClient
from .models import ModelClient


@dataclass
class Environment:
    model: ModelClient
    lookup: LookupClient
    site: str = ""


def prompt_for(order: dict, task: dict) -> str:
    compact = {
        "order_id": order.get("order_id"),
        "customer": order.get("customer"),
        "status": order.get("status"),
        "eta": order.get("eta"),
    }
    question = task.get("question") or "What is the status of this order?"
    return (
        "FICTIONAL DATA. Invented for the E3 lab. No real personal data.\n"
        f"Question: {question}\n"
        f"ORDER_JSON: {json.dumps(compact)}\n"
        "Reply with one short sentence that names the order id, the normalized status, and the ETA if present."
    )


def handle(env: Environment, task: dict) -> dict:
    order_id = task["order_id"]
    order = env.lookup.get_order(order_id)
    if not order:
        return {
            "id": task.get("id") or order_id,
            "order_id": order_id,
            "ok": False,
            "status": "not_found",
            "customer": None,
            "email": None,
            "eta": None,
            "reply": f"Order {order_id} was not found.",
        }
    reply = env.model.complete(prompt_for(order, task))
    return {
        "id": task.get("id") or order_id,
        "order_id": order.get("order_id", order_id),
        "ok": True,
        "status": order.get("status"),
        "customer": order.get("customer"),
        "email": order.get("email"),
        "eta": order.get("eta"),
        "reply": reply,
    }


def run_tasks(env: Environment, tasks: list[dict]) -> list[dict]:
    return [handle(env, t) for t in tasks]
