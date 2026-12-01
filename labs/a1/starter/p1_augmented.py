"""Pattern 1: the augmented LLM. One call, with retrieval (the order record) done by code.

PROVIDED as the worked example: every other pattern is built from this block, and it is the
baseline they must beat. Read it, run it, then build p2-p7. Each file must stay under 100 lines.
"""

from common import ANSWER_FORMAT, POLICY, find_order_id, get_order, llm, parse_answer

SYSTEM = (
    "You are the returns assistant for Northwind Outfitters. Apply this policy exactly.\n\n"
    f"{POLICY}\n\n{ANSWER_FORMAT}"
)


def build_prompt(question: str) -> str:
    oid = find_order_id(question)
    record = get_order(oid) if oid else '{"error": "no order id in the message"}'
    return (
        f"Order record:\n{record}\n\nCustomer message:\n{question}\n\n"
        "Work it out in at most 5 short lines (days vs window, category rule, condition, fees, shipping), then the JSON."
    )


def solve(question: str) -> dict | None:
    return parse_answer(llm(build_prompt(question), system=SYSTEM, max_tokens=300))
