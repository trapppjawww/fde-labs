"""Pattern 5: orchestrator-workers. An orchestrator splits the request into one subtask per item,
workers judge each item in parallel, and code combines the results.

Unlike chaining, the number of subtasks isn't known in advance: it depends on the request.
"""

import json

from common import POLICY, find_order_id, get_order, llm, parallel, parse_json_tail

ORCHESTRATOR = (
    "Split a returns request into subtasks: one per item the customer wants to return. Use the item's exact "
    "name from the order record and its condition: unused, opened, worn or defective.\n"
    'Reply with only a JSON list, like [{"item": "fleece", "condition": "unused"}].'
)

WORKER = (
    "You judge ONE item of a return under this policy. Ignore shipping fees; they are handled elsewhere.\n\n"
    f"{POLICY}\n\n"
    'Think in at most 3 short lines, then end with one line of JSON: {"refund_usd": <number for this item, 0 if not refundable>}'
)


def judge(record: str, task: dict) -> float:
    prompt = f"Order record:\n{record}\n\nItem: {task.get('item')}\nCondition: {task.get('condition')}"
    out = parse_json_tail(llm(prompt, system=WORKER, max_tokens=200), "refund_usd")
    try:
        return float(out["refund_usd"]) if out else 0.0
    except (TypeError, ValueError):
        return 0.0


def solve(question: str) -> dict | None:
    oid = find_order_id(question)
    if not oid:
        return None
    record = get_order(oid)
    tasks = parse_json_tail(llm(f"Order record:\n{record}\n\nCustomer message:\n{question}", system=ORCHESTRATOR, max_tokens=150))
    if not isinstance(tasks, list) or not tasks:
        return None
    tasks = [t for t in tasks if isinstance(t, dict)]
    refunds = parallel([(lambda t=t: judge(record, t)) for t in tasks])
    total = sum(refunds)
    if any(t.get("condition") == "defective" and r > 0 for t, r in zip(tasks, refunds)):
        total += float(json.loads(record).get("shipping_usd", 0))  # synthesis rule lives in code
    total = round(total, 2)
    return {"eligible": total > 0, "refund_usd": total}
