"""Load an experiment config as written, including a one-line model or prompt swap."""

from __future__ import annotations

import json
from pathlib import Path


def load_config(path: Path | str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if "outputs" not in data:
        raise ValueError("experiment config must name an outputs set")
    data.setdefault("gate", {"metric": "pass_rate", "max_drop": 0.05, "min_samples": 30})
    return data


def with_swap(cfg: dict, **changes) -> dict:
    """Return a copy with the named fields replaced (the 'one-line model swap')."""
    out = dict(cfg)
    out.update(changes)
    return out
