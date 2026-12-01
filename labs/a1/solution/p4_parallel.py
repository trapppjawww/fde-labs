"""Pattern 4: parallelization (voting). Ask the same question 3 times in parallel, take the majority.

Costs 3x the baseline, but latency stays close to one call because the calls run at the same time.
"""

from collections import Counter

from common import llm, parallel, parse_answer

from .p1_augmented import SYSTEM, build_prompt

VOTES = 3
TEMPERATURE = 0.7  # some diversity, otherwise every vote is the same


def solve(question: str) -> dict | None:
    prompt = build_prompt(question)
    texts = parallel([
        (lambda i=i: llm(prompt, system=SYSTEM, max_tokens=300, temperature=TEMPERATURE, sample=i))
        for i in range(VOTES)
    ])
    answers = [a for a in map(parse_answer, texts) if a]
    if not answers:
        return None
    counts = Counter((a["eligible"], a["refund_usd"]) for a in answers)
    (eligible, refund), _ = counts.most_common(1)[0]  # ties go to the earliest answer
    return {"eligible": eligible, "refund_usd": refund}
