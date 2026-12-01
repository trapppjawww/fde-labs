"""Pattern 5: orchestrator-workers. An orchestrator splits the request into one subtask per item,
workers judge each item in parallel, and code combines the results.

Build:
  solve(question):
    - orchestrator llm() call -> JSON list [{"item": ..., "condition": ...}] (None if it isn't a list)
    - one worker llm() call per item, run with common.parallel; each returns {"refund_usd": n} for its item.
      A worker sees only the order record and ITS item + condition, not the customer's message.
    - synthesis in code: sum the items; add the order's shipping_usd once if any defective item got money back
    - return {"eligible": total > 0, "refund_usd": round(total, 2)}
"""

import json  # noqa: F401

from common import POLICY, find_order_id, get_order, llm, parallel, parse_json_tail  # noqa: F401


def solve(question: str) -> dict | None:
    raise NotImplementedError("TODO")
