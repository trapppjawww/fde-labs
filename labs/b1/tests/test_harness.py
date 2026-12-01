from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from _base import LAB, is_solution, load_mod
from runtime.runner import CappedModel, HarnessResult, grade_task, run_tasks
from runtime.stub import ModelTurn, StubModel
from runtime.tools import ToolHost, format_result
from runtime.workspace import Workspace


class FormatResultTest(unittest.TestCase):
    def test_ok_and_error_share_the_same_opening_marker(self):
        ok = format_result("read", {"path": "README.md"}, {"ok": True, "content": "hi"})
        err = format_result("read", {"path": "README.md"}, {"ok": False, "content": "not found"})
        self.assertTrue(ok.startswith("[tool:read path=README.md]\n"))
        self.assertTrue(err.startswith("[tool:read path=README.md]\n"))
        self.assertIn("status=ok", ok)
        self.assertIn("status=error", err)


class PolicyHarnessTest(unittest.TestCase):
    def test_solution_passes_practice_and_starter_does_not(self):
        pack = LAB / "data" / "practice"
        with tempfile.TemporaryDirectory() as tmp:
            summary = run_tasks(load_mod("harness").run_harness, pack, Path(tmp) / "work")
        if is_solution():
            self.assertEqual(summary["passed"], 10, summary["tasks"])
        else:
            self.assertLess(summary["passed"], 10)

    def test_solution_emits_stream_and_appends_results(self):
        if not is_solution():
            self.skipTest("stream and append are required of the reference harness")
        pack = LAB / "data" / "practice"
        tasks = json.loads((pack / "tasks.json").read_text(encoding="utf-8"))
        task = next(t for t in tasks if t["id"] == "missing-file")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "repo"
            import shutil

            shutil.copytree(pack / "repo", work)
            host = ToolHost(Workspace(work))
            result = load_mod("harness").run_harness(
                task["prompt"],
                host,
                CappedModel(StubModel(task)),
                max_turns=8,
                budget_tokens=4000,
            )
            grade = grade_task(result, task, Workspace(work))
        self.assertIsInstance(result, HarnessResult)
        kinds = [e["event"] for e in result.events]
        self.assertIn("tool", kinds)
        self.assertIn("tool_result", kinds)
        self.assertIn("final", kinds)
        self.assertIn("stop", kinds)
        self.assertEqual(result.answer, "not found")
        self.assertEqual(result.stop, "final")
        self.assertTrue(grade["ok"], grade)

    def test_solution_stops_at_max_turns(self):
        if not is_solution():
            self.skipTest("max turns is required of the reference harness")

        class LoopModel:
            def complete(self, messages, tools=None):
                return ModelTurn(text="again", tool="bash", args={"command": "pwd"})

        with tempfile.TemporaryDirectory() as tmp:
            host = ToolHost(Workspace(Path(tmp)))
            result = load_mod("harness").run_harness(
                "loop",
                host,
                LoopModel(),
                max_turns=3,
                budget_tokens=8000,
            )
        self.assertEqual(result.stop, "max_turns")
        self.assertEqual(result.turns, 3)
        self.assertEqual(result.events[-1]["event"], "stop")

    def test_solution_stops_on_budget(self):
        if not is_solution():
            self.skipTest("a lab-token budget is required of the reference harness")

        class LoopModel:
            def complete(self, messages, tools=None):
                return ModelTurn(text="again", tool="bash", args={"command": "pwd"})

        with tempfile.TemporaryDirectory() as tmp:
            host = ToolHost(Workspace(Path(tmp)))
            result = load_mod("harness").run_harness(
                "loop " * 200,
                host,
                LoopModel(),
                max_turns=20,
                budget_tokens=40,
            )
        self.assertEqual(result.stop, "budget")
