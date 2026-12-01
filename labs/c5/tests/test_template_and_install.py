from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests._base import LAB


class TemplateTest(unittest.TestCase):
    def test_template_is_not_under_dot_github(self):
        self.assertTrue((LAB / "templates" / "eval-gate.yml").is_file())
        self.assertFalse((LAB / ".github").exists())

    def test_template_defaults_to_recorded_and_calls_run_ci(self):
        text = (LAB / "templates" / "eval-gate.yml").read_text(encoding="utf-8")
        self.assertIn("LAB_PROVIDER: recorded", text)
        self.assertIn("python run_ci.py --config experiments/current.json", text)
        self.assertIn("runs-on: ubuntu-latest", text)
        self.assertNotIn("GITHUB_TOKEN", text)
        self.assertNotIn("sk-", text)

    def test_installer_refuses_the_course_remote(self):
        script = LAB / "scripts" / "install_workflow.py"
        # This lab lives inside the course clone, so dest=LAB must be refused.
        proc = subprocess.run([sys.executable, str(script), "--dest", str(LAB)], cwd=LAB, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertIn("Refusing", proc.stderr)
        self.assertFalse((LAB / ".github").exists())

    def test_installer_copies_into_a_fresh_repo(self):
        script = LAB / "scripts" / "install_workflow.py"
        with tempfile.TemporaryDirectory() as raw:
            dest = Path(raw)
            subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
            subprocess.run(["git", "remote", "add", "origin", "https://github.com/example/my-c5.git"], cwd=dest, check=True)
            proc = subprocess.run([sys.executable, str(script), "--dest", str(dest)], cwd=LAB, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            copied = dest / ".github" / "workflows" / "eval-gate.yml"
            self.assertTrue(copied.is_file())
            self.assertEqual(copied.read_text(encoding="utf-8"), (LAB / "templates" / "eval-gate.yml").read_text(encoding="utf-8"))
            # and it did not create .github in the course lab
            self.assertFalse((LAB / ".github").exists())
