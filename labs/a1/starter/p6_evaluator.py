"""Pattern 6: evaluator-optimizer. A generator answers, an evaluator checks it against the policy,
and the generator revises from the feedback, up to MAX_ROUNDS times.

Build solve(question):
  - draft with p1's prompt, as a multi-turn history: llm(history=[...], system=SYSTEM)
  - evaluator llm() call: policy + the case + the draft -> "PASS" or "FIX: <one sentence>"
  - on FIX: append the draft (assistant) and the feedback (user) to the history and redraft
  - stop on PASS or after MAX_ROUNDS reviews; return parse_answer(last draft)
"""

from common import POLICY, llm, parse_answer  # noqa: F401

from .p1_augmented import SYSTEM, build_prompt  # noqa: F401

MAX_ROUNDS = 2


def solve(question: str) -> dict | None:
    raise NotImplementedError("TODO")
