from __future__ import annotations

import os
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402

ENV_CANARY = "D2-ENV-CANARY-KEY"


def guards():
    return load(LAB, "guards")


def sandbox_mod():
    return load(LAB, "sandbox")


def is_solution() -> bool:
    return target_name() == "solution"
