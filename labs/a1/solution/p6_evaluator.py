"""Pattern 6: evaluator-optimizer. A generator answers, an evaluator checks it against the policy,
and the generator revises from the feedback, up to MAX_ROUNDS times.

Worth it when there are clear criteria to check against and a revision can actually fix things.
"""

from common import POLICY, llm, parse_answer

from .p1_augmented import SYSTEM, build_prompt

MAX_ROUNDS = 2

EVALUATOR = (
    "You review a returns decision against this policy.\n\n"
    f"{POLICY}\n\n"
    "Check: days vs the right window (tier and category), the category rule, the condition, restocking fees, "
    "and the shipping rule. If the final JSON is correct reply exactly PASS. Otherwise reply FIX: and one "
    "sentence saying what is wrong."
)


def solve(question: str) -> dict | None:
    prompt = build_prompt(question)
    history = [{"role": "user", "content": prompt}]
    draft = llm(history=history, system=SYSTEM, max_tokens=300)
    for _ in range(MAX_ROUNDS):
        verdict = llm(f"{prompt}\n\nProposed answer:\n{draft}", system=EVALUATOR, max_tokens=80).strip()
        if verdict.upper().startswith("PASS"):
            break
        history += [
            {"role": "assistant", "content": draft},
            {"role": "user", "content": f"A reviewer says: {verdict}\nRedo it and end with the JSON."},
        ]
        draft = llm(history=history, system=SYSTEM, max_tokens=300)
    return parse_answer(draft)
