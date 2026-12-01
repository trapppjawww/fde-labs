"""Pattern 2: prompt chaining. Step 1 extracts facts, a code gate checks them, step 2 decides.

Build:
  extract(question) -> (order_id, facts) or None
    - one llm() call that returns ONLY a JSON list: [{"item": <exact name from the order>, "condition": ...}]
      with condition one of unused | opened | worn | defective
    - the GATE, in plain code: every item name exists in the order and every condition is valid,
      otherwise return None (no second call: a cheap, early failure)
  solve(question) -> {"eligible": bool, "refund_usd": float} or None
    - a second llm() call with the policy, the order record and the extracted facts

eval.py also uses extract() for the bonus "chain step 1 + policy as code" row.
Tools: common.find_order_id, get_order, parse_json_tail, parse_answer, POLICY, ANSWER_FORMAT
"""

from common import ANSWER_FORMAT, POLICY, find_order_id, get_order, llm, parse_answer, parse_json_tail  # noqa: F401

CONDITIONS = {"unused", "opened", "worn", "defective"}


def extract(question: str):
    raise NotImplementedError("TODO: step 1 + gate")


def solve(question: str) -> dict | None:
    raise NotImplementedError("TODO: step 2")
