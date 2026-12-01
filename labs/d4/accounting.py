"""Token envelopes and USD costs from this lab's pricing.json (Research, 2026-12-01).

Actual spend on the graded path is $0 (deterministic models, no live provider).
The numbers in the report are what the same token counts would cost on the
billed models in pricing.json. Local wall times are measured on this box;
they are not a hosted-API latency.
"""

from __future__ import annotations

import json
from pathlib import Path

from labkit.pricing import estimate_cost, load_prices

LAB = Path(__file__).resolve().parent

# Model ids as they appear in pricing.json (Research, updated 2026-12-01).
CHEAP = "gpt-6-luna"          # $0.10 / $0.50 per 1M input/output tokens
EXPENSIVE = "gpt-6.1-terra"   # $1.00 / $5.00 per 1M input/output tokens

# Same approximation labkit uses for a pre-flight budget check (chars/4).
# The lab bills this envelope so costs stay reproducible without a vendor tokenizer.
def approx_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def prices(lab_dir: Path | None = None) -> dict:
    return load_prices(lab_dir or LAB)


def priced(model: str, input_tokens: int, output_tokens: int, lab_dir: Path | None = None) -> float:
    """USD for one call, using pricing.json. Unknown models raise."""
    cost = estimate_cost(prices(lab_dir), model, int(input_tokens), int(output_tokens))
    if cost is None:
        raise ValueError(f"model {model!r} is not in pricing.json")
    return float(cost)


def load_catalog(lab_dir: Path | None = None) -> dict:
    path = (lab_dir or LAB) / "data" / "catalog.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_tasks(name: str = "tasks.json", lab_dir: Path | None = None) -> list[dict]:
    path = (lab_dir or LAB) / "data" / name
    return json.loads(path.read_text(encoding="utf-8"))["tasks"]


def price_row(model: str, lab_dir: Path | None = None) -> dict:
    table = prices(lab_dir)
    entry = table.get(model) or table.get(model.split("/", 1)[-1])
    if entry is None:
        raise ValueError(f"model {model!r} is not in pricing.json")
    return entry
