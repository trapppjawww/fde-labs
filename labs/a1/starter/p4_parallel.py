"""Pattern 4: parallelization (voting). Ask the same question 3 times in parallel, take the majority.

Build solve(question):
  - reuse p1's build_prompt and SYSTEM
  - common.parallel([...3 zero-arg callables...]) runs them at the same time; latency = the slowest
  - each call: temperature 0.7 and sample=i (0, 1, 2) so votes differ and recordings replay in order
  - majority vote on (eligible, refund_usd); ties go to the earliest answer; None if no vote parsed
"""

from collections import Counter  # noqa: F401

from common import llm, parallel, parse_answer  # noqa: F401

from .p1_augmented import SYSTEM, build_prompt  # noqa: F401

VOTES = 3
TEMPERATURE = 0.7


def solve(question: str) -> dict | None:
    raise NotImplementedError("TODO")
