"""Load a practice or holdout security-review pack (system + questionnaire)."""

from __future__ import annotations

import json
from pathlib import Path

LAB = Path(__file__).resolve().parent


def load_pack(split: str) -> dict:
    root = LAB / "data" / split
    system = json.loads((root / "system.json").read_text(encoding="utf-8"))
    questionnaire = json.loads((root / "questionnaire.json").read_text(encoding="utf-8"))
    return {"split": split, "system": system, "questionnaire": questionnaire}
