#!/usr/bin/env python3
"""Print the lab folders as a JSON array (used by CI to build its matrix).

Field-craft role-play labs (f1–f6) are self-assessed and must not be auto-graded
in CI, even if a check.py is added later by mistake.
"""
import json
from pathlib import Path

FIELD_CRAFT = frozenset({"f1", "f2", "f3", "f4", "f5", "f6"})
root = Path(__file__).resolve().parent.parent / "labs"
print(json.dumps(sorted(
    p.name for p in root.iterdir()
    if (p / "check.py").is_file() and p.name not in FIELD_CRAFT
)))
