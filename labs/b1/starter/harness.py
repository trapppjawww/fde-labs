"""Starter harness. It runs a tool, but it does not append the result or stop on a budget.

The official runner still applies a safety cap so this file cannot hang CI.
"""

from __future__ import annotations

import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from runtime.runner import HarnessResult  # noqa: E402


def run_harness(
    task_prompt: str,
    host,
    model,
    *,
    max_turns: int,
    budget_tokens: int,
) -> HarnessResult:
    # Intentionally ignores max_turns and budget_tokens.
    del max_turns, budget_tokens
    messages = [{"role": "user", "content": task_prompt}]
    # No stream events, no system prompt, no append of tool results.
    while True:
        out = model.complete(messages)
        if getattr(out, "final", None) or not getattr(out, "tool", None):
            text = getattr(out, "final", None) or getattr(out, "text", "") or ""
            return HarnessResult(answer=text, events=[], turns=1, tokens=0, stop="final")
        # Run the tool, then ask again without appending the result.
        host.run(out.tool, out.args or {})
