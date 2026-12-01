#!/usr/bin/env python3
"""L.5: prove the lab works in a freshly rebuilt devcontainer. Run it INSIDE the container.

  Codespaces:  Command Palette > "Codespaces: Rebuild Container" > Full Rebuild, then
               python l5_container.py
  Local:       devcontainer up --workspace-folder . --remove-existing-container
               devcontainer exec --workspace-folder . python l5_container.py

Checks the pinned tools, runs the lab harness (python check.py --ci), and writes
runs/l5-container.json, which check.py reads. Nothing leaves the container; no key needed.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
WANT = {"python": "3.12", "gitleaks": "8.30.1", "pre-commit": "4.7.0"}


def _version(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout + ""
    except (OSError, subprocess.TimeoutExpired):
        return ""
    m = re.search(r"\d+\.\d+\.\d+", out)
    return m.group(0) if m else ""


def _image() -> str:
    text = (LAB / ".devcontainer" / "devcontainer.json").read_text(encoding="utf-8")
    m = re.search(r'"image"\s*:\s*"([^"]+)"', text)
    return m.group(1) if m else ""


def main() -> int:
    marker = Path.home() / ".fde-post-create"
    pre_commit = shutil.which("pre-commit") or str(Path.home() / ".local" / "bin" / "pre-commit")
    got = {
        "python": platform.python_version(),
        "gitleaks": _version(["gitleaks", "version"]),
        "pre-commit": _version([pre_commit, "--version"]),
    }
    checks = {
        "inside the lab devcontainer (FDE_DEVCONTAINER=1)": os.environ.get("FDE_DEVCONTAINER") == "1",
        "post-create ran in this container": marker.is_file(),
        **{f"{k} {WANT[k]}": got[k].startswith(WANT[k]) for k in WANT},
    }
    print("L.5 container check")
    for name, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    print("  ...running the lab harness: python check.py --ci")
    env = dict(os.environ, LAB_PROVIDER="recorded")
    h = subprocess.run([sys.executable, "check.py", "--ci"], cwd=LAB, capture_output=True, text=True, env=env, timeout=900)
    harness_ok = h.returncode == 0
    print("\n".join("    " + ln for ln in h.stdout.strip().splitlines()[-6:]))
    print(f"  {'PASS' if harness_ok else 'FAIL'}  harness passes in this container")
    record = {
        "format": "l5-container/1",
        "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "codespaces": os.environ.get("CODESPACES") == "true",
        "image": _image(),
        "versions": got,
        "post_create_at": marker.read_text().strip() if marker.is_file() else None,
        "checks": checks,
        "harness_ok": harness_ok,
    }
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "l5-container.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    ok = harness_ok and all(checks.values())
    print("\nL.5 done: wrote runs/l5-container.json" if ok else "\nL.5 not done yet: fix the FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
