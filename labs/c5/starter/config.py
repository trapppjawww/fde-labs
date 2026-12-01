"""Starter config loader. It reads the file but ignores a one-line model/prompt swap."""

from __future__ import annotations

import json
from pathlib import Path


def load_config(path: Path | str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    # TODO: honor the experiment's model, prompt, outputs and gate settings as written.
    # The starter always scores the baseline outputs, so a regressing PR looks fine.
    data = dict(data)
    data["outputs"] = "baseline"
    data.pop("limit", None)
    return data
