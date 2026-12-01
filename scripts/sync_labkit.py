#!/usr/bin/env python3
"""Vendor the shared pieces into every lab so each labs/<id>/ folder works as a
standalone template (copy it out and it still runs, scans and tests).

Sources of truth:  labkit/  and  template/   (edit these, never the copies)
  python scripts/sync_labkit.py          # copy into labs/*/ and the repo root
  python scripts/sync_labkit.py --check  # CI: fail if any copy is out of date
"""

from __future__ import annotations

import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_PKG = ROOT / "labkit"
TEMPLATE = ROOT / "template"
ROOT_FILES = [".gitignore", ".gitleaks.toml", ".pre-commit-config.yaml", ".devcontainer", "scripts/install-hook.sh"]


def files_under(base: Path) -> list[Path]:
    return sorted(p.relative_to(base) for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def plan() -> list[tuple[Path, Path]]:
    pairs: list[tuple[Path, Path]] = []
    for lab in sorted((ROOT / "labs").iterdir()):
        if not lab.is_dir():
            continue
        for rel in files_under(SRC_PKG):
            pairs.append((SRC_PKG / rel, lab / "labkit" / rel))
        for rel in files_under(TEMPLATE):
            pairs.append((TEMPLATE / rel, lab / rel))
    for name in ROOT_FILES:
        src = TEMPLATE / name
        if src.is_dir():
            for rel in files_under(src):
                pairs.append((src / rel, ROOT / name / rel))
        else:
            pairs.append((src, ROOT / name))
    return pairs


def stale_vendored() -> list[Path]:
    """Files in a lab's labkit/ that no longer exist in the source package."""
    out = []
    for lab in (ROOT / "labs").iterdir():
        vend = lab / "labkit"
        if vend.is_dir():
            for rel in files_under(vend):
                if not (SRC_PKG / rel).exists():
                    out.append(vend / rel)
    return out


def main() -> int:
    check = "--check" in sys.argv
    drift = [dst for src, dst in plan() if not dst.exists() or not filecmp.cmp(src, dst, shallow=False)]
    extra = stale_vendored()
    if check:
        for p in drift + extra:
            print(f"out of sync: {p.relative_to(ROOT)}")
        if drift or extra:
            print("Run: python scripts/sync_labkit.py")
            return 1
        print("All vendored copies are in sync.")
        return 0
    for src, dst in plan():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    for p in extra:
        p.unlink()
    print(f"Synced {len(plan())} files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
