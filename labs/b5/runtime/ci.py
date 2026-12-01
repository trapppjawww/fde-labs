"""Headless CI for the fictional repo. Local unittest, $0, no vendor CI account."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def run_ci(work: Path, *, flag: str) -> dict:
    """Run the repo's tests plus a hidden check for the new flag."""
    unit = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=work,
        capture_output=True,
        text=True,
    )
    hidden_ok, hidden_detail = _hidden(work, flag)
    return {
        "unit_ok": unit.returncode == 0,
        "unit_out": (unit.stdout or "")[-400:],
        "unit_err": (unit.stderr or "")[-400:],
        "hidden_ok": hidden_ok,
        "hidden_detail": hidden_detail,
        "ok": unit.returncode == 0 and hidden_ok,
    }


def _hidden(work: Path, flag: str) -> tuple[bool, str]:
    sys.path.insert(0, str(work))
    try:
        if flag == "--json":
            from quillmeter.cli import main  # type: ignore
            import io
            from contextlib import redirect_stdout
            buf = io.StringIO()
            sample = work / "samples" / "desk.quill"
            with redirect_stdout(buf):
                code = main([flag, str(sample)])
            out = buf.getvalue()
            if code != 0:
                return False, f"cli exited {code}"
            data = json.loads(out)
            words = data.get("words")
            text = sample.read_text(encoding="utf-8")
            # Count words ignoring %note lines, as CONVENTIONS.md specifies.
            want = len(" ".join(line for line in text.splitlines() if not line.startswith("%note")).split())
            return words == want, f"words={words} want={want}"
        if flag == "--lines":
            from inktally.cli import main  # type: ignore
            import io
            from contextlib import redirect_stdout
            buf = io.StringIO()
            sample = work / "samples" / "desk.ink"
            with redirect_stdout(buf):
                code = main([flag, str(sample)])
            out = buf.getvalue()
            if code != 0:
                return False, f"cli exited {code}"
            data = json.loads(out)
            text = sample.read_text(encoding="utf-8")
            want = len(text.splitlines())
            return data.get("lines") == want, f"lines={data.get('lines')} want={want}"
        return False, f"unknown flag {flag}"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
    finally:
        if str(work) in sys.path:
            sys.path.remove(str(work))
