"""Pattern 3: routing. A cheap first call picks a category; each route gets a short, focused prompt.

Only the policy sections a route needs go into its prompt, so prompts are shorter and the
model has less to get confused by.
"""

from common import ANSWER_FORMAT, find_order_id, get_order, llm, parse_answer, policy_sections

ROUTES = {
    "defective": ["defective", "shipping", "refund"],
    "electronics": ["electronics", "refund"],
    "apparel": ["window", "apparel", "refund"],
    "software": ["window", "software", "refund"],
    "final_sale": ["final_sale", "defective", "shipping"],
    "multi_item": list(policy_sections()),
}

ROUTER = (
    "Label a returns request with exactly one word:\n"
    "defective - the customer says an item is broken, faulty or damaged (only one item in the request)\n"
    "multi_item - the customer wants to return two or more items\n"
    "electronics, apparel, software or final_sale - otherwise, the category of the single item in the order record\n"
    "Reply with the label only."
)


def route(question: str, record: str) -> str:
    label = llm(f"Order record:\n{record}\n\nCustomer message:\n{question}", system=ROUTER, max_tokens=5)
    label = label.strip().lower().strip(".").replace(" ", "_")
    if label == "gear":
        label = "apparel"
    return label if label in ROUTES else "multi_item"


def solve(question: str) -> dict | None:
    oid = find_order_id(question)
    record = get_order(oid) if oid else '{"error": "no order id"}'
    label = route(question, record)
    sections = policy_sections()
    rules = "\n\n".join(f"## {name}\n{sections[name]}" for name in ROUTES[label])
    system = (
        "You are the returns assistant for Northwind Outfitters. Today's date is 2026-11-30. "
        f"Apply these rules exactly.\n\n{rules}\n\n{ANSWER_FORMAT}"
    )
    prompt = f"Order record:\n{record}\n\nCustomer message:\n{question}\n\nWork it out in at most 5 short lines, then the JSON."
    return parse_answer(llm(prompt, system=system, max_tokens=300))
