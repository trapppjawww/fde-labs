"""Official uncompacted baseline: stable prefix, no compaction, can exhaust the budget."""

from __future__ import annotations

from pathlib import Path

# Import the same stable system builder as the reference so the prefix can hit.
from solution.policy import Policy as CompactPolicy


class Policy(CompactPolicy):
    name = "uncompacted"

    def compact(self, messages: list[dict], *, used: int, threshold: int) -> list[dict]:
        del used, threshold
        rest = [m for m in messages if m.get("role") != "system"]
        return [{"role": "system", "content": self.system_prompt()}] + rest
