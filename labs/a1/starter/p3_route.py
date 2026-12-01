"""Pattern 3: routing. A cheap first call picks a category; each route gets a short, focused prompt.

Build:
  route(question, record) -> one label from ROUTES (fall back to "multi_item" on anything unexpected)
    - a tiny llm() call (max_tokens ~5) that replies with the label only
  solve(question) -> answer dict or None
    - a system prompt with ONLY the policy sections listed for that route, plus ANSWER_FORMAT

Tools: common.policy_sections() -> {"window": "...", "electronics": "...", ...}
"""

from common import ANSWER_FORMAT, find_order_id, get_order, llm, parse_answer, policy_sections  # noqa: F401

ROUTES = {
    "defective": ["defective", "shipping", "refund"],
    "electronics": ["electronics", "refund"],
    "apparel": ["window", "apparel", "refund"],
    "software": ["window", "software", "refund"],
    "final_sale": ["final_sale", "defective", "shipping"],
    "multi_item": list(policy_sections()),
}


def route(question: str, record: str) -> str:
    raise NotImplementedError("TODO")


def solve(question: str) -> dict | None:
    raise NotImplementedError("TODO")
