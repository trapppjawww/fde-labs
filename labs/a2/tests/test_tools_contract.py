"""Design contract for YOUR tool set (LAB_TARGET=starter, the default) or the reference (solution).

These are generic: they don't care what you name things, only that the set follows the rules.
"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from crm import CRM, STAGES, ToolError  # noqa: E402
from labkit.target import load  # noqa: E402

tools = load(LAB, "tools")
CRYPTIC = {"q", "id", "cid", "uid", "txt", "who", "x", "obj", "type", "flags", "include"}
ACTIONABLE = re.compile(r"e\.g\.|example|missing|did you mean|closest|one of|use |try |pass |give |must|required|available|"
                        r"yyyy-mm-dd|ask the user|call again|look .* up", re.I)


def sample_args(schema: dict) -> dict:
    out = {}
    for name, p in (schema.get("properties") or {}).items():
        if "enum" in p:
            out[name] = p["enum"][0]
        elif p.get("type") == "integer":
            out[name] = 3
        elif "date" in name or "YYYY-MM-DD" in p.get("description", ""):
            out[name] = "2026-12-04"
        elif name in ("text", "title", "note"):
            out[name] = "Follow up on pricing"
        else:
            out[name] = "Globex"
    return out


class Shape(unittest.TestCase):
    def test_count_and_names(self):
        names = [t["name"] for t in tools.TOOLS]
        self.assertTrue(3 <= len(names) <= 8, f"{len(names)} tools: consolidate to 3-8")
        self.assertEqual(len(names), len(set(names)), "duplicate tool names")
        for n in names:
            self.assertRegex(n, r"^crm_[a-z]+(_[a-z]+)+$", f"{n}: use crm_<verb>_<thing> in snake_case")

    def test_descriptions_and_params(self):
        for t in tools.TOOLS:
            self.assertTrue(60 <= len(t.get("description", "")) <= 700, f"{t['name']}: description 60-700 chars")
            schema = t.get("parameters", {})
            props = schema.get("properties", {})
            for p, spec in props.items():
                self.assertNotIn(p, CRYPTIC, f"{t['name']}.{p}: name parameters for what they mean")
                self.assertGreaterEqual(len(spec.get("description", "")), 10, f"{t['name']}.{p}: describe it")
            self.assertTrue(set(schema.get("required", [])) <= set(props), f"{t['name']}: required lists unknown params")

    def test_poka_yoke(self):
        for t in tools.TOOLS:
            for p, spec in t.get("parameters", {}).get("properties", {}).items():
                if "stage" in p:
                    self.assertIn("enum", spec, f"{t['name']}.{p}: stages must be an enum")
                    self.assertTrue(set(spec["enum"]) - {"open"} <= set(STAGES), f"{t['name']}.{p}: unknown stage")
                if "date" in p:
                    self.assertIn("YYYY-MM-DD", spec.get("description", ""), f"{t['name']}.{p}: say the date format")

    def test_definitions_stay_small(self):
        self.assertLessEqual(len(json.dumps(tools.TOOLS)) // 4, 1500, "tool definitions over ~1,500 tokens")


class Behaviour(unittest.TestCase):
    def test_no_crash_and_actionable_errors(self):
        for t in tools.TOOLS:
            for args in ({}, sample_args(t.get("parameters", {})), {"nonsense": "zzz", "limit": 999}):
                try:
                    out = tools.call(CRM(), t["name"], args)
                except ToolError as e:
                    msg = str(e)
                    self.assertGreaterEqual(len(msg), 25, f"{t['name']}({args}): error too terse: {msg!r}")
                    self.assertNotRegex(msg, r"^(error \d+|err_\w+)$", f"{t['name']}: error codes say nothing")
                    self.assertRegex(msg, ACTIONABLE, f"{t['name']}({args}): say what to do next: {msg!r}")
                    continue
                except Exception as e:  # noqa: BLE001
                    self.fail(f"{t['name']}({args}) crashed with {type(e).__name__}: {e}")
                self.assertIsInstance(out, str)
                self.assertLessEqual(len(out), 2500, f"{t['name']}({args}): result too long ({len(out)} chars)")

    def test_unknown_tool_is_a_tool_error(self):
        with self.assertRaises(ToolError):
            tools.call(CRM(), "crm_does_not_exist", {})

    def test_every_job_is_covered(self):
        """Each job the bad set could do must still be possible (by name, via the tool review)."""
        import review

        problems = review.problems(LAB / (("solution" if tools.__name__.startswith("solution") else "starter"))
                                   / "tool_review.md", [t["name"] for t in tools.TOOLS])
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()


class BadSetFailsTheContract(unittest.TestCase):
    """Sanity check: the starting point breaks most rules above."""

    def test_bad_set(self):
        import bad_tools

        names = [t["name"] for t in bad_tools.TOOLS]
        self.assertGreater(len(names), 8)
        self.assertFalse(any(re.match(r"^crm_", n) for n in names))
        self.assertTrue(all(len(t["description"]) < 60 for t in bad_tools.TOOLS))
        params = {p for t in bad_tools.TOOLS for p in t["parameters"].get("properties", {})}
        self.assertTrue(params & CRYPTIC)
        with self.assertRaises(ToolError) as cm:
            bad_tools.call(CRM(), "get", {"id": "nope"})
        self.assertNotRegex(str(cm.exception), ACTIONABLE)
