"""Pattern 7: an autonomous agent. The model chooses tools in a loop until it answers.

The model directs the path, so cost and latency vary per question. The step budget (L.6)
is what stops it from looping forever.
"""

from common import calculate, get_order, get_policy, llm, parse_json_tail
from labkit import Budget, BudgetExceeded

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

TOOLS = {
    "get_order": lambda a: get_order(a.get("order_id", "")),
    "get_policy": lambda a: get_policy(a.get("section", "")),
    "calculator": lambda a: str(calculate(a.get("expression", ""))),
}


def solve(question: str) -> dict | None:
    budget = Budget(max_steps=MAX_STEPS)
    history = [{"role": "user", "content": question}]
    try:
        while True:
            budget.step()
            reply = llm(history=history, system=SYSTEM, max_tokens=120)
            action = parse_json_tail(reply, "tool") or {}
            name, args = action.get("tool"), action.get("args") or {}
            if name == "final_answer":
                if isinstance(args.get("eligible"), bool):
                    return {"eligible": args["eligible"], "refund_usd": round(float(args.get("refund_usd") or 0), 2)}
                obs = "final_answer needs eligible (true/false) and refund_usd (number)."
            elif name in TOOLS:
                try:
                    obs = TOOLS[name](args)
                except Exception as e:  # noqa: BLE001 - tool errors go back to the model
                    obs = f"error: {e}"
            else:
                obs = "Invalid action. Reply with one JSON action from the list."
            history += [{"role": "assistant", "content": reply}, {"role": "user", "content": f"Observation: {obs}"}]
    except BudgetExceeded:
        return None  # out of steps: no answer is better than a runaway bill
    finally:
        solve.last_steps = budget.steps  # for the eval report
