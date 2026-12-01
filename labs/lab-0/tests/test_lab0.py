"""lab-0 tests: run in recorded mode, no key, $0."""

from __future__ import annotations

import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import check
import drill
import run


class Lab0Tests(unittest.TestCase):
    def test_recorded_run_logs_model_tokens_cost(self):
        with tempfile.TemporaryDirectory() as d:
            lab = Path(d)
            shutil.copytree(run.LAB / "fixtures", lab / "fixtures")
            shutil.copy(run.LAB / "pricing.json", lab / "pricing.json")
            with mock.patch.object(run, "LAB", lab), mock.patch.dict(os.environ, {"LAB_PROVIDER": "recorded"}):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(run.main([]), 0)
            line = json.loads((lab / "runs" / "runs.jsonl").read_text().splitlines()[-1])
        self.assertTrue(line["ok"])
        self.assertEqual(line["mode"], "recorded")
        self.assertEqual(line["cost_usd"], 0.0)
        self.assertGreater(line["input_tokens"], 0)
        self.assertNotIn("text", line)

    def test_ci_checks_pass(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(check.main(["--ci"]), 0, buf.getvalue())

    def test_setup_record_parsing(self):
        text = (run.LAB / "SETUP_RECORD.md").read_text()
        filled = text.replace("YYYY-MM-DD", "2026-12-01").replace("- [ ] $0: recorded mode only", "- [x] $0: recorded mode only")
        with tempfile.TemporaryDirectory() as d:
            Path(d, "SETUP_RECORD.md").write_text(filled)
            with mock.patch.object(check, "LAB", Path(d)):
                res = check.check_setup_record()
        self.assertTrue(all(r.ok for r in res), res)

    def test_paid_route_requires_cap(self):
        text = (run.LAB / "SETUP_RECORD.md").read_text().replace("YYYY-MM-DD", "2026-12-01")
        text = text.replace("- [ ] Paid key on one provider", "- [x] Paid key on one provider")
        with tempfile.TemporaryDirectory() as d:
            Path(d, "SETUP_RECORD.md").write_text(text)
            with mock.patch.object(check, "LAB", Path(d)):
                res = check.check_setup_record()
        self.assertFalse(res[1].ok)

    def test_fake_key_shape(self):
        k = drill.fake_key()
        self.assertTrue(k.startswith("fdelab_" + "fake_"))
        self.assertEqual(len(k), len("fdelab_fake_") + 32)

    @unittest.skipUnless(shutil.which("gitleaks"), "gitleaks not installed")
    def test_scan_catches_fake_key(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(drill.selftest(), 0)


if __name__ == "__main__":
    unittest.main()
