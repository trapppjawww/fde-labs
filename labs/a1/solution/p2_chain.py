"""Pattern 2: prompt chaining. Step 1 extracts facts, a code gate checks them, step 2 decides.

Each step is a smaller, easier task than doing everything in one call, and the gate stops a
bad extraction before it costs a second call.
"""

import json

from common import ANSWER_FORMAT, POLICY, find_order_id, get_order, llm, parse_answer, parse_json_tail

CONDITIONS = {"unused", "opened", "worn", "defective"}

EXTRACT = (
    "Extract the facts of a return request. For each item the customer wants to return, give its exact name "
    "from the order record and its condition: unused (new, unworn, sealed, never redeemed), opened (opened, "
    "downloaded, tried but works), worn (worn or used), or defective (broken, faulty, damaged on arrival).\n"
    'Reply with only a JSON list, like [{"item": "fleece", "condition": "unused"}].'
)

DECIDE = (
    "You are the returns assistant for Northwind Outfitters. Apply this policy exactly to the facts given.\n\n"
    f"{POLICY}\n\n{ANSWER_FORMAT}"
)


def extract(question: str):
    """Step 1 + gate. Returns (order_id, facts) or None when the gate fails."""
    oid = find_order_id(question)
    if not oid:
        return None
    record = get_order(oid)
    facts = parse_json_tail(llm(f"Order record:\n{record}\n\nCustomer message:\n{question}", system=EXTRACT, max_tokens=150))
    names = {i["name"] for i in json.loads(record).get("items", [])}
    if not isinstance(facts, list) or not facts:
        return None
    for f in facts:  # the gate: plain code, no model call
        if not isinstance(f, dict) or f.get("item") not in names or f.get("condition") not in CONDITIONS:
            return None
    return oid, facts


def solve(question: str) -> dict | None:
    got = extract(question)
    if got is None:
        return None
    oid, facts = got
    prompt = (
        f"Order record:\n{get_order(oid)}\n\nItems to return and their condition:\n{json.dumps(facts)}\n\n"
        "Work it out in at most 5 short lines, then the JSON."
    )
    return parse_answer(llm(prompt, system=DECIDE, max_tokens=300))
