"""The loop and the grader (no model: a scripted fake stands in for complete())."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

import agent  # noqa: E402
import bad_tools  # noqa: E402
from labkit import Completion  # noqa: E402


def scripted(*turns):
    """Each turn is either a final text or a list of (tool, args) calls."""
    it = iter(turns)

    def fake(messages, **kw):
        t = next(it)
        calls = [] if isinstance(t, str) else [{"id": f"c{i}", "name": n, "arguments": a} for i, (n, a) in enumerate(t)]
        return Completion(t if isinstance(t, str) else "", "fake", "fake", 100, 10, 0, 0.0, "live", tool_calls=calls)
    return fake


class Loop(unittest.TestCase):
    def test_tool_results_go_back_and_errors_are_observations(self):
        fake = scripted([("upd_deal_stage", {"deal": "dl_999", "stage": "won"})],
                        [("upd_deal_stage", {"deal": "dl_305", "stage": "negotiation"})], "Done.")
        with mock.patch.object(agent, "complete", side_effect=fake):
            tr = agent.run_task({"id": "x", "request": "move it"}, bad_tools)
        self.assertEqual([c["error"] for c in tr["calls"]], ["tool_error", None])
        self.assertEqual(tr["final"], "Done.")
        self.assertEqual(tr["state"]["deals"][4]["stage"], "negotiation")
        self.assertEqual(tr["input_tokens"], 300)

    def test_crash_is_counted_not_raised(self):
        class Broken:
            TOOLS = [{"name": "crm_boom", "description": "d", "parameters": {"type": "object", "properties": {}}}]

            @staticmethod
            def call(crm, name, args):
                raise KeyError("oops")

        with mock.patch.object(agent, "complete", side_effect=scripted([("crm_boom", {})], "ok")):
            tr = agent.run_task({"id": "x", "request": "go"}, Broken)
        self.assertEqual(tr["calls"][0]["error"], "crash")

    def test_step_limit(self):
        loop = [[("list_all_contacts", {})]] * agent.MAX_STEPS
        with mock.patch.object(agent, "complete", side_effect=scripted(*loop)):
            tr = agent.run_task({"id": "x", "request": "go"}, bad_tools)
        self.assertEqual(tr["stop"], "step_limit")


class Grader(unittest.TestCase):
    def trace(self, final="", writes=(), deals=None, notes=None, tasks=None):
        from crm import CRM

        st = CRM().data
        if deals:
            for d in st["deals"]:
                d.update(deals.get(d["id"], {}))
        st["notes"] += notes or []
        st["tasks"] += tasks or []
        return {"final": final, "writes": list(writes), "state": st}

    def test_checks(self):
        tasks = {t["id"]: t for t in agent.load_tasks("dev")}
        self.assertTrue(agent.grade(tasks["d03"], self.trace("Open pipeline at Globex: $127,000."))[0])
        self.assertFalse(agent.grade(tasks["d03"], self.trace("$127,000", writes=[{"op": "set"}]))[0])
        self.assertTrue(agent.grade(tasks["d06"], self.trace("ok", [{}], deals={"dl_303": {"stage": "closed_won"}}))[0])
        self.assertFalse(agent.grade(tasks["d06"], self.trace("ok", [{}], deals={"dl_303": {"stage": "won"}}))[0])
        task = {"title": "Call Dana", "assignee": "u_1", "due_date": "2026-12-04", "related_id": "ct_203", "done": False}
        self.assertTrue(agent.grade(tasks["d05"], self.trace("ok", [{}], tasks=[task]))[0])
        self.assertFalse(agent.grade(tasks["d05"], self.trace("ok", [{}], tasks=[{**task, "due_date": "this friday"}]))[0])

    def test_suites_are_separate(self):
        dev, hold = agent.load_tasks("dev"), agent.load_tasks("holdout")
        self.assertEqual((len(dev), len(hold)), (12, 12))
        self.assertFalse({t["request"] for t in dev} & {t["request"] for t in hold})


if __name__ == "__main__":
    unittest.main()
