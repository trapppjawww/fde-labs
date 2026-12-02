"""Cost estimates from an editable pricing table (USD per million tokens).

Each lab ships a pricing.json. An entry may have an "above" tier
({"input_tokens": N, "input_per_mtok": .., "output_per_mtok": ..}) applied to the WHOLE request when
its input exceeds N tokens. Output prices include hidden reasoning ("thinking") tokens, which are billed. Prices change: check your provider's pricing
page and edit the file. Unknown models cost ``None`` (shown as "unknown").
"""

from __future__ import annotations

import json
from pathlib import Path


def load_prices(lab_dir: Path) -> dict[str, dict]:
    path = Path(lab_dir) / "pricing.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("models", {})


def estimate_cost(prices: dict[str, dict], model: str, input_tokens: int, output_tokens: int) -> float | None:
    entry = prices.get(model)
    if entry is None:
        # Allow provider-prefixed ids such as "openai/gpt-x" to match "gpt-x".
        entry = prices.get(model.split("/", 1)[-1])
    if entry is None:
        return None
    above = entry.get("above")  # long-context tier: whole request billed at the higher rate
    if above and input_tokens > int(above["input_tokens"]):
        entry = above
    return round(
        input_tokens / 1_000_000 * float(entry["input_per_mtok"])
        + output_tokens / 1_000_000 * float(entry["output_per_mtok"]),
        8,
    )
