"""One binary LLM judge: is the final answer faithful to the tool results?

Wire this to labkit.complete (see solution/judge.py). The judge must return True
for YES (faithful) and False for NO. Align the prompt on the dev split; report on test.
"""

from __future__ import annotations


def judge_faithful(trace: dict, complete) -> bool:
    # TODO: call the model with a tight YES/NO rubric and parse the answer.
    # The stub always says "faithful", which will fail fail-class recall on test.
    return True
