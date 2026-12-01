"""Starter sandbox: still runs on the host (full environment, no isolation).
It does use a temporary workspace so a test run does not write into the lab folder.
Replace this with a jail that cannot read host files, cannot see keys, cannot use the
network, and deletes its workspace on teardown.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


class Sandbox:
    def __init__(self, workspace: Path | None = None) -> None:
        if workspace is None:
            self.workspace = Path(tempfile.mkdtemp(prefix="d2-starter-"))
            self._owns_workspace = True
        else:
            self.workspace = Path(workspace).resolve()
            self.workspace.mkdir(parents=True, exist_ok=True)
            self._owns_workspace = False
        self.backend = "host"
        self.closed = False

    def run(self, code: str, timeout: float = 5.0) -> dict:
        # TODO: run inside a jail and scrub keys from the environment.
        try:
            p = subprocess.run(
                [sys.executable, "-c", code],
                cwd=str(self.workspace),
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "stdout": "", "stderr": "timeout", "returncode": 124}
        return {"ok": p.returncode == 0, "stdout": p.stdout, "stderr": p.stderr, "returncode": p.returncode}

    def teardown(self) -> None:
        # TODO: if you keep a stronger jail, this must still delete the workspace.
        self.closed = True
        if self._owns_workspace and self.workspace.exists():
            shutil.rmtree(self.workspace, ignore_errors=True)
