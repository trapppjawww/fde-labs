"""The support agent under test: a returns agent that can hand billing questions to a sub-agent.

This file is shared (not in starter/ or solution/). What you write is the instrumentation
around it (`starter/instrument.py`) and the diagnosis (`starter/diagnose.py`).
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import store
from labkit import complete

LAB = Path(__file__).resolve().parent
MAX_STEPS = 6
MAX_TOKENS = 250
DEFAULT_FIXTURE_SET = "qwen2.5-3b"

RETURNS_SYSTEM = (
    "You are the returns agent for Northwind Outfitters. Today is 2026-11-30. "
    "Use tools to look up orders and policy, to open a ticket, or to ask the billing specialist "
    "about invoices and charges. When you have the answer, reply in plain language with the facts "
    "(order id, dates, amounts, ticket id). Do not invent ids."
)
BILLING_SYSTEM = (
    "You are the billing specialist for Northwind Outfitters. Use lookup_invoice to inspect a charge, "
    "then answer in one or two sentences with the invoice id and what the customer owes."
)

RETURNS_TOOLS = [
    {"name": "lookup_order", "description": "Look up one order by its id (O-NNNN). Returns item, amount, dates, status and customer contact details.",
     "parameters": {"type": "object", "properties": {"order_id": {"type": "string", "description": "Order id, e.g. 'O-1001'."}}, "required": ["order_id"]}},
    {"name": "lookup_policy", "description": "Read one returns-policy section: window, electronics, shipping or refund.",
     "parameters": {"type": "object", "properties": {"section": {"type": "string", "description": "window | electronics | shipping | refund"}}, "required": ["section"]}},
    {"name": "create_ticket", "description": "Open a support ticket on an existing order.",
     "parameters": {"type": "object", "properties": {
         "order_id": {"type": "string", "description": "Order id to attach the ticket to."},
         "reason": {"type": "string", "description": "Short reason, e.g. 'damaged on arrival'."}}, "required": ["order_id", "reason"]}},
    {"name": "ask_billing", "description": "Hand a billing question to the billing specialist sub-agent. Use it for invoices, double charges and what a customer owes.",
     "parameters": {"type": "object", "properties": {"question": {"type": "string", "description": "The billing question, including any invoice id."}}, "required": ["question"]}},
]
BILLING_TOOLS = [
    {"name": "lookup_invoice", "description": "Look up one invoice by its id (INV-NN).",
     "parameters": {"type": "object", "properties": {"invoice_id": {"type": "string", "description": "Invoice id, e.g. 'INV-44'."}}, "required": ["invoice_id"]}},
]


def _call_tool(name: str, args: dict, bug: str | None) -> str:
    if name == "lookup_order":
        return store.lookup_order(args.get("order_id", ""), bug=bug)
    if name == "lookup_policy":
        return store.lookup_policy(args.get("section", ""), bug=bug)
    if name == "create_ticket":
        return store.create_ticket(args.get("order_id", ""), args.get("reason", ""), bug=bug)
    if name == "lookup_invoice":
        return store.lookup_invoice(args.get("invoice_id", ""), bug=bug)
    return f"Error: unknown tool {name}."


def _loop(question: str, system: str, tools: list, inst, complete_fn, settings, fixture_set,
          *, agent_name: str, bug: str | None, nest_billing: bool) -> str:
    messages = [{"role": "user", "content": question}]
    final = ""
    for _ in range(MAX_STEPS):
        t0 = time.perf_counter()
        if bug == "slow_chat":
            time.sleep(1.5)
        with inst.chat(agent_name) as ch:
            c = complete_fn(messages, system=system, max_tokens=MAX_TOKENS, temperature=0.0, tools=tools,
                            settings=settings, lab_dir=LAB, fixture_set=fixture_set)
            ch.record(c, messages, system, elapsed_ms=(time.perf_counter() - t0) * 1000)
        if not c.tool_calls:
            final = c.text
            break
        messages.append(c.message)
        for tc in c.tool_calls:
            name, args = tc["name"], tc.get("arguments") or {}
            with inst.tool(name, tc.get("id"), args, agent_name) as th:
                if name == "ask_billing" and nest_billing:
                    result = run_billing(str(args.get("question", question)), inst, complete_fn, settings,
                                         fixture_set, bug=bug)
                else:
                    try:
                        result = _call_tool(name, args, bug)
                    except Exception as e:  # noqa: BLE001 - tool errors go back to the model
                        th.error(type(e).__name__, str(e))
                        result = f"Error: {e}"
                th.result(result)
            messages.append({"role": "tool", "tool_call_id": tc["id"], "name": name, "content": result})
    return final


def run_billing(question, inst, complete_fn, settings, fixture_set, bug=None) -> str:
    with inst.agent("billing", conversation_id=None):
        return _loop(question, BILLING_SYSTEM, BILLING_TOOLS, inst, complete_fn, settings, fixture_set,
                     agent_name="billing", bug=bug, nest_billing=False)


def run_task(question: str, inst, *, complete_fn=complete, settings=None, fixture_set=None,
             bug: str | None = None, conversation_id: str | None = None) -> dict:
    store.TICKETS.clear()
    cid = conversation_id or "conv-local"
    with inst.agent("returns", conversation_id=cid):
        answer = _loop(question, RETURNS_SYSTEM, RETURNS_TOOLS, inst, complete_fn, settings, fixture_set,
                       agent_name="returns", bug=bug, nest_billing=True)
    return {"question": question, "answer": answer, "tickets": list(store.TICKETS)}


def load_tasks(name: str = "dev") -> list[dict]:
    path = LAB / "data" / f"tasks_{name}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
