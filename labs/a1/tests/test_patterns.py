"""Pattern contracts, with a scripted fake model (no provider, no recordings, instant).

The fake replies are scripted per test, so these check each pattern's CONTROL FLOW (calls made,
gates, votes, synthesis, loops), not the model's quality. eval.py measures quality.
"""

import json
import sys
import threading
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

import common  # noqa: E402
from labkit.target import load, target_name  # noqa: E402


class Fake:
    """Replies from a list (in call order) or from a function of the call."""

    def __init__(self, replies=None, fn=None):
        self.replies, self.fn, self.calls = list(replies or []), fn, []
        self.lock = threading.Lock()

    def __call__(self, messages, system, max_tokens, temperature, sample):
        with self.lock:
            call = {"messages": messages, "system": system or "", "temperature": temperature, "sample": sample}
            self.calls.append(call)
            text = self.fn(call) if self.fn else (self.replies.pop(0) if self.replies else "")
        return type("C", (), {"text": text, "input_tokens": 10, "output_tokens": 5, "latency_ms": 100,
                              "mode": "live", "cost_usd": 0.0, "recorded_latency_ms": None})()


def P(name):
    return load(LAB, name)


class Base(unittest.TestCase):
    def use(self, fake):
        common.set_backend(fake)
        self.addCleanup(common.set_backend, None)
        return fake


class Structure(unittest.TestCase):
    def test_each_pattern_is_plain_python_under_100_lines(self):
        for i, name in enumerate(["p1_augmented", "p2_chain", "p3_route", "p4_parallel", "p5_orchestrator",
                                  "p6_evaluator", "p7_agent"], 1):
            path = LAB / target_name() / f"{name}.py"
            lines = [x for x in path.read_text().splitlines() if x.strip()]
            self.assertLess(len(lines), 100, path.name)
            self.assertTrue(callable(getattr(P(name), "solve", None)), name)
            src = path.read_text()
            for fw in ("langchain", "llama_index", "crewai", "autogen", "openai import", "anthropic import"):
                self.assertNotIn(fw, src, f"{name}: plain Python and labkit only")


class Chain(Base):
    def test_extract_then_decide(self):
        f = self.use(Fake(['[{"item": "headlamp", "condition": "opened"}]', 'Days 8.\n{"eligible": true, "refund_usd": 34}']))
        self.assertEqual(P("p2_chain").solve("Return the headlamp from O-1004, opened."), {"eligible": True, "refund_usd": 34.0})
        self.assertEqual(len(f.calls), 2)

    def test_gate_stops_a_bad_extraction_before_the_second_call(self):
        for bad in ['[{"item": "toaster", "condition": "opened"}]', '[{"item": "headlamp", "condition": "meh"}]', "no json"]:
            f = self.use(Fake([bad, '{"eligible": true, "refund_usd": 1}']))
            self.assertIsNone(P("p2_chain").solve("Return the headlamp from O-1004."), bad)
            self.assertEqual(len(f.calls), 1, bad)

    def test_extract_returns_order_and_facts(self):
        self.use(Fake(['[{"item": "fleece", "condition": "unused"}]']))
        oid, facts = P("p2_chain").extract("O-1010: return the fleece")
        self.assertEqual((oid, facts), ("O-1010", [{"item": "fleece", "condition": "unused"}]))


class Route(Base):
    def test_route_picks_a_focused_prompt(self):
        f = self.use(Fake(["electronics", '{"eligible": false, "refund_usd": 0}']))
        P("p3_route").solve("Return the GPS watch from O-1005, sealed.")
        self.assertEqual(len(f.calls), 2)
        second = f.calls[1]["system"]
        sec = common.policy_sections()
        self.assertIn(sec["electronics"], second)
        self.assertNotIn(sec["apparel"], second)

    def test_unknown_label_falls_back_to_the_full_policy(self):
        f = self.use(Fake(["banana", '{"eligible": false, "refund_usd": 0}']))
        P("p3_route").solve("Return the GPS watch from O-1005.")
        for text in common.policy_sections().values():
            self.assertIn(text, f.calls[1]["system"])


class Parallel(Base):
    def test_majority_vote_over_three_parallel_samples(self):
        votes = {0: '{"eligible": true, "refund_usd": 40}', 1: '{"eligible": true, "refund_usd": 34}',
                 2: 'x {"eligible": true, "refund_usd": 34}'}
        f = self.use(Fake(fn=lambda c: votes[c["sample"]]))
        ans, st = common.measure(P("p4_parallel").solve, "Return the headlamp from O-1004, opened.")
        self.assertEqual(ans, {"eligible": True, "refund_usd": 34.0})
        self.assertEqual(sorted(c["sample"] for c in f.calls), [0, 1, 2])
        self.assertTrue(all(c["temperature"] and c["temperature"] > 0 for c in f.calls))
        self.assertEqual(st.latency_ms, 100, "parallel calls: latency is the slowest branch, not the sum")
        self.assertEqual(st.calls, 3)


class Orchestrator(Base):
    def test_one_worker_per_item_and_synthesis_in_code(self):
        # call 1 = orchestrator; then one worker per item. A worker sees only the order record and
        # ITS item + condition (not the customer's message), so "defective" marks the socks worker.
        def fn(c):
            if len(f.calls) == 1:
                return '[{"item": "wool socks 3-pack", "condition": "defective"}, {"item": "daypack", "condition": "unused"}]'
            return '{"refund_usd": 18}' if "defective" in c["messages"][-1]["content"] else 'ok {"refund_usd": 140}'
        f = self.use(Fake(fn=fn))
        ans, st = common.measure(P("p5_orchestrator").solve, "Order O-1012: socks have a hole; return the unused daypack too.")
        self.assertEqual(ans, {"eligible": True, "refund_usd": 165.0})  # 18 + 140 + 7 shipping
        self.assertEqual(len(f.calls), 3)
        self.assertEqual(st.latency_ms, 200, "orchestrator + parallel workers = 2 sequential steps")


class Evaluator(Base):
    def test_revises_on_fix_and_stops_on_pass(self):
        f = self.use(Fake(['{"eligible": true, "refund_usd": 40}', "FIX: opened electronics have a 15% fee.",
                           '{"eligible": true, "refund_usd": 34}', "PASS"]))
        self.assertEqual(P("p6_evaluator").solve("Return the headlamp from O-1004, opened."), {"eligible": True, "refund_usd": 34.0})
        self.assertEqual(len(f.calls), 4)
        self.assertIn("15% fee", json.dumps(f.calls[2]["messages"]))

    def test_stops_after_max_rounds(self):
        f = self.use(Fake(fn=lambda c: "FIX: no." if "Proposed answer" in json.dumps(c["messages"]) else '{"eligible": false, "refund_usd": 0}'))
        P("p6_evaluator").solve("Return the headlamp from O-1004.")
        self.assertEqual(len(f.calls), 1 + 2 * P("p6_evaluator").MAX_ROUNDS)


class Agent(Base):
    def test_uses_tools_then_answers(self):
        f = self.use(Fake(['{"tool": "get_order", "args": {"order_id": "O-1004"}}',
                           '{"tool": "get_policy", "args": {"section": "electronics"}}',
                           '{"tool": "calculator", "args": {"expression": "40 * 0.85"}}',
                           '{"tool": "final_answer", "args": {"eligible": true, "refund_usd": 34}}']))
        self.assertEqual(P("p7_agent").solve("Return the opened headlamp from O-1004."), {"eligible": True, "refund_usd": 34.0})
        self.assertEqual(len(f.calls), 4)
        seen = json.dumps(f.calls[3]["messages"])
        self.assertIn("days_since_delivery", seen)
        self.assertIn("restocking", seen)
        self.assertIn("34.0", seen)

    def test_bad_actions_get_an_observation_not_a_crash(self):
        f = self.use(Fake(["I think yes", '{"tool": "rm_rf", "args": {}}',
                           '{"tool": "final_answer", "args": {"eligible": false, "refund_usd": 0}}']))
        self.assertEqual(P("p7_agent").solve("O-1007 refund?"), {"eligible": False, "refund_usd": 0.0})
        self.assertEqual(len(f.calls), 3)

    def test_step_budget_stops_a_looping_agent(self):
        f = self.use(Fake(fn=lambda c: '{"tool": "get_order", "args": {"order_id": "O-1004"}}'))
        self.assertIsNone(P("p7_agent").solve("O-1004?"))
        self.assertEqual(len(f.calls), P("p7_agent").MAX_STEPS)


if __name__ == "__main__":
    unittest.main()
