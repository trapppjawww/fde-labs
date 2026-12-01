"""Hidden end-to-end tests. A local Node toy browser; no Playwright cloud, $0."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

BROWSER = Path(__file__).resolve().parent / "browser.mjs"


def run_suite(app_root: Path, *, title: str, storage_key: str) -> dict:
    proc = subprocess.run(
        ["node", str(BROWSER), str(app_root), title, storage_key],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0 and not proc.stdout.strip():
        return {
            "passed": 0,
            "total": 5,
            "checks": [{"id": "browser", "ok": False, "detail": (proc.stderr or proc.stdout or "browser failed")[-400]}],
        }
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {
            "passed": 0,
            "total": 5,
            "checks": [{"id": "browser", "ok": False, "detail": (proc.stdout or proc.stderr or "bad json")[-400]}],
        }
