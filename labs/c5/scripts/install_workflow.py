#!/usr/bin/env python3
"""Copy templates/eval-gate.yml into a learner repo's .github/workflows/.

Refuses to install into the course repositories (trapppjawww/fde-labs,
trapppjawww/fde-learn) so a local mistake cannot bypass safe-push.sh or
start Actions on those remotes.

  python scripts/install_workflow.py
  python scripts/install_workflow.py --dest /path/to/your/lab-copy
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
TEMPLATE = LAB / "templates" / "eval-gate.yml"
BLOCKED_REMOTES = ("trapppjawww/fde-labs", "trapppjawww/fde-learn")


def remotes(dest: Path) -> str:
    git = dest / ".git"
    # dest may be the lab folder inside a larger clone — walk up for .git
    here = dest
    for _ in range(8):
        if (here / ".git").exists():
            r = subprocess.run(["git", "remote", "-v"], cwd=here, capture_output=True, text=True)
            return (r.stdout or "") + (r.stderr or "")
        if here.parent == here:
            break
        here = here.parent
    return ""


def looks_like_course_repo(dest: Path) -> str | None:
    text = remotes(dest.resolve())
    for token in BLOCKED_REMOTES:
        if token in text:
            return token
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default=".", help="repo root that will receive .github/workflows/eval-gate.yml")
    a = ap.parse_args()
    dest = Path(a.dest).resolve()
    if not TEMPLATE.is_file():
        print(f"missing template: {TEMPLATE}", file=sys.stderr)
        return 2
    blocked = looks_like_course_repo(dest)
    if blocked:
        print(
            f"Refusing to install into a checkout of {blocked}.\n"
            "Copy this lab out (scripts/new-from-lab.sh) or clone YOUR fork, then run this again.\n"
            "The course grades `python run_ci.py` locally; it does not run Actions on the course remotes.",
            file=sys.stderr,
        )
        return 2
    target_dir = dest / ".github" / "workflows"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "eval-gate.yml"
    shutil.copy2(TEMPLATE, target)
    print(f"copied {TEMPLATE.name} -> {target}")
    print("Enable Actions on a fork before you expect a GitHub run. The local graded path is: python run_ci.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
