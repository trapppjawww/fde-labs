from __future__ import annotations

import json
import unittest

import agent
from _base import billing_script, inst, order_script, redact_mod, sample_mod
from otel import Tracer


class InstrumentTest(unittest.TestCase):
    def run_script(self, script, question="What's the status of order O-1001?", **kw):
        tracer = Tracer()
        instrument = inst(tracer, **kw)
        agent.run_task(question, instrument, complete_fn=script, conversation_id="conv-test")
        return tracer

    def test_span_tree_and_attribute_names(self):
        traces = self.run_script(order_script()).traces()
        self.assertEqual(len(traces), 1)
        names = [s["name"] for s in traces[0]["spans"]]
        self.assertEqual(names, ["invoke_agent returns", "chat", "execute_tool lookup_order", "chat"])
        root, chat, tool, _ = traces[0]["spans"]
        self.assertEqual(root["attributes"]["gen_ai.operation.name"], "invoke_agent")
        self.assertEqual(root["attributes"]["gen_ai.agent.name"], "returns")
        self.assertEqual(root["attributes"]["gen_ai.conversation.id"], "conv-test")
        self.assertEqual(chat["kind"], "CLIENT")
        self.assertEqual(chat["attributes"]["gen_ai.operation.name"], "chat")
        self.assertEqual(chat["attributes"]["gen_ai.provider.name"], "recorded")
        self.assertEqual(chat["attributes"]["gen_ai.request.model"], "qwen2.5:3b")
        self.assertEqual(chat["attributes"]["gen_ai.usage.input_tokens"], 100)
        self.assertEqual(chat["attributes"]["gen_ai.usage.output_tokens"], 20)
        self.assertEqual(tool["attributes"]["gen_ai.operation.name"], "execute_tool")
        self.assertEqual(tool["attributes"]["gen_ai.tool.name"], "lookup_order")
        self.assertEqual(tool["attributes"]["gen_ai.tool.call.id"], "c1")
        # children nest under the agent
        self.assertEqual(chat["parent_span_id"], root["span_id"])
        self.assertEqual(tool["parent_span_id"], root["span_id"])

    def test_sub_agent_is_a_child_span(self):
        spans = self.run_script(billing_script(), "Why was I charged twice on INV-44?").traces()[0]["spans"]
        names = [s["name"] for s in spans]
        self.assertIn("invoke_agent billing", names)
        self.assertIn("execute_tool lookup_invoice", names)
        self.assertIn("execute_tool ask_billing", names)
        by = {s["name"]: s for s in spans}
        self.assertEqual(by["invoke_agent billing"]["parent_span_id"], by["execute_tool ask_billing"]["span_id"])
        self.assertEqual(by["execute_tool lookup_invoice"]["parent_span_id"], by["invoke_agent billing"]["span_id"])
        self.assertEqual(by["invoke_agent billing"]["attributes"]["gen_ai.agent.name"], "billing")

    def test_pii_is_redacted_in_the_export(self):
        blob = json.dumps(self.run_script(order_script()).traces())
        self.assertNotIn("dana.lee@initech.example", blob)
        self.assertNotIn("555-010-1001", blob)
        self.assertNotIn("+1-555-010-1001", blob)
        # the placeholders should be there if messages/results were recorded
        self.assertIn("[EMAIL]", blob)
        self.assertIn("[PHONE]", blob)

    def test_tool_error_sets_span_status(self):
        script = order_script()
        script.turns[0]["tool_calls"] = [{"id": "c1", "name": "create_ticket", "arguments": {"order_id": "O-9999", "reason": "x"}}]
        spans = self.run_script(script, "please open a ticket").traces()[0]["spans"]
        err = next(s for s in spans if s["name"] == "execute_tool create_ticket")
        self.assertEqual(err["status"], "ERROR")
        self.assertEqual(err["attributes"].get("error.type"), "ValueError")


class RedactSampleTest(unittest.TestCase):
    def test_redact_walks_nested_values(self):
        out = redact_mod.redact({"email": "raj.patel@globex.example",
                                 "ok": ["call +1-555-010-1002 please", {"n": 3}]})
        self.assertEqual(out["email"], "[EMAIL]")
        self.assertEqual(out["ok"][0], "call [PHONE] please")
        self.assertEqual(out["ok"][1]["n"], 3)

    def test_sample_keeps_errors_and_slow_and_rates_the_rest(self):
        err = {"spans": [{"name": "chat", "status": "ERROR", "duration_ms": 10, "parent_span_id": None}]}
        slow = {"spans": [{"name": "invoke_agent returns", "status": "OK", "duration_ms": 2500, "parent_span_id": None}]}
        fast = {"spans": [{"name": "invoke_agent returns", "status": "OK", "duration_ms": 40, "parent_span_id": None}]}
        rng = __import__("random").Random(0)
        self.assertTrue(sample_mod.should_keep(err, rate=0, rng=rng))
        self.assertTrue(sample_mod.should_keep(slow, rate=0, slow_ms=2000, rng=rng))
        kept = sum(sample_mod.should_keep(fast, rate=0.2, rng=__import__("random").Random(i)) for i in range(200))
        self.assertTrue(20 <= kept <= 60, f"expected about 40/200 at rate 0.2, got {kept}")
        self.assertFalse(sample_mod.should_keep(fast, rate=0, rng=rng))


if __name__ == "__main__":
    unittest.main()
