#!/usr/bin/env python3
"""Predict what one guarded run costs BEFORE you run it (assessment: within 25%).

  python estimate.py           # the facts you need
  python estimate.py 0.0042    # save your prediction (USD) to estimate.json
  python loop_agent.py         # then measure; python check.py compares the two
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from loop_agent import MAX_STEPS, OBSERVATION, PRICE, SYSTEM  # noqa: E402
from mock_provider import REPLY  # noqa: E402

FIRST_INPUT = (len(SYSTEM) + 8 + len("Has my refund for O-77 gone through?") + 8) // 4
PER_STEP_ADDED = (len(REPLY) + 8 + len("Observation: ") + len(OBSERVATION) + 8) // 4
OUTPUT_PER_CALL = len(REPLY) // 4


def main() -> int:
    if len(sys.argv) > 1:
        usd = float(sys.argv[1])
        (LAB / "estimate.json").write_text(json.dumps({"predicted_usd": usd}) + "\n")
        print(f"saved: predicted ${usd} for one guarded run. Now: python loop_agent.py && python check.py")
        return 0
    print(f"""Facts for one guarded run on the mock provider:
  model price          ${PRICE[0]} per 1M input tokens, ${PRICE[1]} per 1M output tokens (gpt-6.1-terra)
  calls                {MAX_STEPS} (the step limit stops the loop)
  call 1 input         about {FIRST_INPUT} tokens (system prompt + question)
  each later call      re-sends everything so far, plus about {PER_STEP_ADDED} new tokens
                       (the model's last action + the tool's observation)
  output per call      about {OUTPUT_PER_CALL} tokens

Work out the total cost by hand (or in a few lines of Python), then save it:
  python estimate.py <usd>""")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
