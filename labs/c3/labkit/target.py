"""Pick which implementation a lab's tests and harness run against.

Each build-it lab has ``starter/`` (your code, with TODOs) and ``solution/`` (a reference).
  LAB_TARGET=starter   (default) -> grade your work
  LAB_TARGET=solution            -> run the reference (what CI does to prove the lab works)
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path


def target_name() -> str:
    t = os.environ.get("LAB_TARGET", "starter").strip().lower()
    return t if t in ("starter", "solution") else "starter"


def load(lab_dir: Path | str, module: str, target: str | None = None):
    lab = str(Path(lab_dir).resolve())
    if lab not in sys.path:
        sys.path.insert(0, lab)
    return importlib.import_module(f"{target or target_name()}.{module}")
