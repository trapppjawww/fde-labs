from __future__ import annotations

import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402


def is_solution() -> bool:
    return target_name() == "solution"


def load_mod(name: str):
    return load(LAB, name)
