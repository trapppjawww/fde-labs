from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from change_control import drift, snapshot
from compare import problems as result_problems
from runtime import airgap, start

from _base import LAB, is_solution, load_mod


class DeployTest(unittest.TestCase):
    def test_airgap_practice_matches_gold_for_the_solution(self):
        if not is_solution():
            self.skipTest("starter still points at hosted cloud URLs")
        self._assert_set("practice")

    def test_airgap_holdout_matches_gold_for_the_solution(self):
        if not is_solution():
            self.skipTest("starter's hard-coded tags miss the holdout dialect")
        self._assert_set("holdout")

    def test_starter_deploy_does_not_use_onprem_endpoints(self):
        if is_solution():
            self.skipTest("solution uses the runtime endpoints")
        deploy = load_mod("deploy").deploy
        env = deploy({"site": "oakmere-plant", "model": {"name": "x"}, "erp": {}}, {"model_base_url": "http://127.0.0.1:9/v1", "erp_base_url": "http://127.0.0.1:9"})
        self.assertIn("hosted-llm.example", env.model.base_url)
        self.assertIn("inkwell-cloud.example", env.lookup.base_url)

    def test_cloud_demo_still_works_with_the_frozen_agent(self):
        # The working agent, unchanged, against the JSON API it was written for.
        from run import run_cloud

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "cloud.json"
            summary = run_cloud("practice", dest)
        expected = json.loads((LAB / "data" / "practice" / "expected.json").read_text())
        self.assertEqual(result_problems(summary, expected), [])

    def _assert_set(self, dataset: str) -> None:
        profile = json.loads((LAB / "data" / dataset / "profile.json").read_text())
        tasks = json.loads((LAB / "data" / dataset / "tasks.json").read_text())
        expected = json.loads((LAB / "data" / dataset / "expected.json").read_text())
        allow = load_mod("profile").allow_hosts(profile)
        before = snapshot(LAB)
        svc = start(export_path=LAB / "data" / dataset / "export.xml")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                report = Path(tmp) / "report.html"
                with airgap(allow):
                    summary = load_mod("deploy").run(profile, svc.endpoints, tasks, report)
                self.assertTrue(report.is_file())
                text = report.read_text(encoding="utf-8").lower()
                self.assertIn("<table", text)
                self.assertIn("trade-off", text)
        finally:
            svc.close()
        self.assertEqual(result_problems(summary, expected), [])
        self.assertEqual(drift(before, snapshot(LAB)), [])
