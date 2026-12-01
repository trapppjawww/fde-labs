"""Official change-control rules: the working agent, runtime and datasets stay frozen."""

from __future__ import annotations

import hashlib
from pathlib import Path

LAB = Path(__file__).resolve().parent
FROZEN = ("cloud", "runtime", "data")


def snapshot(root: Path | None = None) -> dict[str, str]:
    root = Path(root or LAB)
    out: dict[str, str] = {}
    for prefix in FROZEN:
        base = root / prefix
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
                continue
            rel = str(path.relative_to(root)).replace("\\", "/")
            out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def drift(before: dict[str, str], after: dict[str, str]) -> list[str]:
    issues: list[str] = []
    for rel, digest in before.items():
        if rel not in after:
            issues.append(f"frozen file removed: {rel}")
        elif after[rel] != digest:
            issues.append(f"frozen file changed: {rel}")
    for rel in after:
        if rel not in before:
            issues.append(f"file added under frozen tree: {rel}")
    return issues
