"""Contract for starter/guard.py (LAB_TARGET=solution runs the reference)."""

import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from labkit import Settings, load_settings  # noqa: E402
from labkit.target import load  # noqa: E402

guard_mod = load(LAB, "guard")
Guard, BudgetStop = guard_mod.Guard, guard_mod.BudgetStop


class GuardUnit(unittest.TestCase):
    def test_cost_per_million_tokens(self):
        g = Guard(5, 1.0, 1.0, 5.0)
        self.assertAlmostEqual(g.cost(1_000_000, 0), 1.0)
        self.assertAlmostEqual(g.cost(2000, 400), 0.002 + 0.002)

    def test_step_limit_stops_the_next_call(self):
        g = Guard(3, 1.0, 1.0, 5.0)
        for _ in range(3):
            g.before_call(10, 10)
            g.after_call(10, 10)
        with self.assertRaises(BudgetStop):
            g.before_call(10, 10)
        self.assertEqual(g.steps, 3)

    def test_after_call_adds_actual_cost(self):
        g = Guard(5, 1.0, 1.0, 5.0)
        g.before_call(1000, 500)
        g.after_call(1000, 100)
        self.assertAlmostEqual(g.spent_usd, 0.0015)

    def test_dollar_limit_is_checked_before_the_call_with_the_worst_case(self):
        g = Guard(100, 0.003, 1.0, 5.0)
        g.before_call(1000, 200)        # worst case $0.002: allowed
        g.after_call(1000, 100)          # actual $0.0015
        with self.assertRaises(BudgetStop):
            g.before_call(1000, 200)     # $0.0015 + up to $0.002 > $0.003: refused BEFORE calling
        self.assertEqual(g.steps, 1)


class KillSwitch(unittest.TestCase):
    def setUp(self):
        from mock_provider import MockProvider
        import loop_agent
        self.loop, self.Mock = loop_agent, MockProvider

    def _settings(self, mock):
        return Settings(provider="openai", model="gpt-6.1-terra", base_url=mock.url, api_key="mock-provider",
                        key_env=None, style="openai", lab_dir=LAB)

    def test_guard_stops_the_loop_before_the_provider_limit(self):
        with self.Mock(limit_usd=0.01) as mock:
            out = self.loop.run(self._settings(mock), Guard(5, 0.005, 1.0, 5.0))
            spent = mock.spent_usd
        self.assertIn("guard stopped it", out["stop"])
        self.assertEqual(out["steps"], 5)
        self.assertLess(spent, 0.01)

    def test_dollar_guard_is_a_second_line(self):
        with self.Mock(limit_usd=0.01) as mock:
            out = self.loop.run(self._settings(mock), Guard(50, 0.002, 1.0, 5.0))
        self.assertIn("dollar limit", out["stop"])

    def test_without_a_guard_the_provider_limit_fires_late(self):
        with self.Mock(limit_usd=0.01) as mock:
            out = self.loop.run(self._settings(mock), None)
            spent = mock.spent_usd
        self.assertIn("project_spend_limit_exceeded", out["stop"])
        self.assertGreater(spent, 0.01)  # the provider noticed after the spend

    def test_real_model_recording_is_stopped_by_the_guard(self):
        s = load_settings(LAB, env={"LAB_PROVIDER": "recorded"})
        out = self.loop.run(s, Guard(5, 0.005, 1.0, 5.0))
        # qwen2.5:3b kept checking. Its real token counts run above chars/4, so the dollar line fires at step 4.
        self.assertIn("guard stopped it", out["stop"])
        self.assertLessEqual(out["steps"], 5)


if __name__ == "__main__":
    unittest.main()
