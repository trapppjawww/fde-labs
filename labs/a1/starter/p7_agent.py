"""Pattern 7: an autonomous agent. The model chooses tools in a loop until it answers.

Build solve(question):
  - the model sees only the question; it must look things up with tools
  - each turn: budget.step(), then llm(history=..., system=SYSTEM); parse one JSON action
    {"tool": ..., "args": {...}} with parse_json_tail(reply, "tool")
  - tools: get_order(order_id), get_policy(section), calculator(expression) -> append the reply
    and "Observation: <result>" to the history; unknown or malformed actions get an error observation
  - final_answer(eligible, refund_usd) ends the loop
  - labkit.Budget(max_steps=MAX_STEPS): on BudgetExceeded return None (no runaway loops; see L.6)
  - set solve.last_steps = budget.steps (eval reports it)
"""

from common import calculate, get_order, get_policy, llm, parse_json_tail  # noqa: F401
from labkit import Budget, BudgetExceeded  # noqa: F401

MAX_STEPS = 8

SYSTEM = (
    "You are the returns agent for Northwind Outfitters. Today is 2026-11-30. You can't see the order or the "
    "policy until you look them up. Reply with exactly ONE JSON action per turn and nothing else:\n"
    '{"tool": "get_order", "args": {"order_id": "O-1234"}}\n'
    '{"tool": "get_policy", "args": {"section": "window|electronics|apparel|software|final_sale|defective|shipping|refund"}}\n'
    '{"tool": "calculator", "args": {"expression": "80 * 0.85 + 70"}}\n'
    '{"tool": "final_answer", "args": {"eligible": true, "refund_usd": 123.45}}\n'
    "Look up the order and every policy section that applies before answering."
)


def solve(question: str) -> dict | None:
    raise NotImplementedError("TODO")
