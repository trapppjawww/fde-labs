from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests._base import LAB, is_solution


def _run(config: str, target: str) -> subprocess.CompletedProcess:
    dash = Path(tempfile.mkdtemp()) / "dashboard.html"
    return subprocess.run(
        [sys.executable, str(LAB / "run_ci.py"), "--config", config, "--target", target,
         "--dashboard", str(dash), "--baseline", str(LAB / "data" / "baseline.json")],
        cwd=LAB, capture_output=True, text=True,
    ), dash


class RunCiTest(unittest.TestCase):
    def test_local_runner_matches_the_workflow_command(self):
        text = (LAB / "templates" / "eval-gate.yml").read_text(encoding="utf-8")
        self.assertIn("python run_ci.py --config experiments/current.json --baseline data/baseline.json --dashboard runs/dashboard.html", text)

    def test_baseline_config_exits_zero_on_the_reference(self):
        if not is_solution():
            self.skipTest("starter always exits 0, including on a regression")
        proc, _ = _run("experiments/current.json", "solution")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_regress_and_holdout_exit_nonzero_on_the_reference(self):
        if not is_solution():
            proc, _ = _run("experiments/regress.json", "starter")
            self.assertEqual(proc.returncode, 0)  # starter ships the regression
            return
        for cfg in ("experiments/regress.json", "experiments/holdout-bad.json", "experiments/small.json"):
            proc, _ = _run(cfg, "solution")
            self.assertEqual(proc.returncode, 1, cfg + "\n" + proc.stdout + proc.stderr)

    def test_improve_exits_zero_and_writes_a_dashboard(self):
        if not is_solution():
            self.skipTest("reference path")
        proc, dash = _run("experiments/improve.json", "solution")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertTrue(dash.is_file())
        html = dash.read_text(encoding="utf-8")
        self.assertIn("Passed", html)
        summary = json.loads((LAB / "runs" / "ci.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["n"], 40)
        self.assertGreaterEqual(summary["pass_rate"], 0.9)
