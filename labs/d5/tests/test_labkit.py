"""labkit tests (synced into every lab). $0: local stub servers only, no network, no keys."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from labkit import LabError, ProviderError, complete
from labkit.config import Settings, load_dotenv, load_settings

FAKE = "test-not-a-real-key"  # low-entropy test value, never a real credential


class _Stub(BaseHTTPRequestHandler):
    status = 200
    seen: list = []
    error_payload = None

    def log_message(self, *a):  # silence
        pass

    def do_POST(self):  # noqa: N802
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).seen.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body})
        tools = bool(body.get("tools"))
        ok_paths = ("/chat/completions", "/messages", "/responses", ":generateContent")
        if type(self).status != 200:
            payload = type(self).error_payload or {"error": {"message": "stub error"}}
        elif self.path.endswith("/chat/completions"):
            msg = {"role": "assistant", "content": "hi from openai-style"}
            if tools:
                msg = {"role": "assistant", "content": "", "tool_calls": [
                    {"id": "c1", "type": "function", "function": {"name": "get_x", "arguments": "{\"n\": 2}"}}]}
            payload = {
                "model": body["model"],
                "choices": [{"message": msg, "finish_reason": "tool_calls" if tools else "stop"}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 5, "completion_tokens_details": {"reasoning_tokens": 3}},
            }
        elif self.path.endswith("/responses"):
            out = [{"type": "reasoning", "id": "rs_1", "encrypted_content": "opaque"}]
            if tools:
                out.append({"type": "function_call", "id": "fc_1", "call_id": "call_9", "name": "get_x", "arguments": "{\"n\": 2}"})
            else:
                out.append({"type": "message", "content": [{"type": "output_text", "text": "hi from responses"}]})
            payload = {"model": body["model"], "status": "completed", "output": out,
                       "usage": {"input_tokens": 13, "output_tokens": 9, "output_tokens_details": {"reasoning_tokens": 4}}}
        elif self.path.endswith("/messages"):
            content = [{"type": "text", "text": "hi from anthropic"}]
            if tools:
                content = [{"type": "thinking", "thinking": "", "signature": "sig"},
                           {"type": "tool_use", "id": "tu_1", "name": "get_x", "input": {"n": 2}}]
            payload = {
                "model": body["model"],
                "content": content,
                "stop_reason": "tool_use" if tools else "end_turn",
                "usage": {"input_tokens": 12, "output_tokens": 6},
            }
        elif self.path.endswith(":generateContent"):
            parts = [{"text": "thinking...", "thought": True}, {"text": "hi from gemini"}]
            if tools:
                parts = [{"functionCall": {"name": "get_x", "args": {"n": 2}}, "thoughtSignature": "ts"}]
            payload = {"modelVersion": "gem-stub", "candidates": [{"content": {"role": "model", "parts": parts},
                                                                 "finishReason": "STOP"}],
                       "usageMetadata": {"promptTokenCount": 14, "candidatesTokenCount": 4, "thoughtsTokenCount": 6}}
        else:
            payload = {"error": {"message": "no route"}}
        data = json.dumps(payload).encode()
        self.send_response(type(self).status if self.path.endswith(ok_paths) else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class StubServer:
    def __enter__(self):
        _Stub.seen = []
        _Stub.status = 200
        _Stub.error_payload = None
        self.httpd = HTTPServer(("127.0.0.1", 0), _Stub)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}/v1"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


MSG = [{"role": "user", "content": "hello"}]


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.lab = Path(self.tmp.name)
        (self.lab / "pricing.json").write_text(json.dumps(
            {"models": {"m-small": {"input_per_mtok": 1.0, "output_per_mtok": 2.0}}}))

    def tearDown(self):
        self.tmp.cleanup()

    def _settings(self, provider, url, style, key=FAKE, model="m-small"):
        return Settings(provider=provider, model=model, base_url=url, api_key=key,
                        key_env="X_KEY" if key else None, style=style, lab_dir=self.lab)

    def test_openai_compatible(self):
        with StubServer() as srv:
            c = complete(MSG, system="sys", settings=self._settings("openai", srv.url, "openai"), lab_dir=self.lab)
            req = _Stub.seen[0]
        self.assertEqual(c.text, "hi from openai-style")
        self.assertEqual((c.input_tokens, c.output_tokens), (11, 5))
        self.assertAlmostEqual(c.cost_usd, 11 / 1e6 * 1.0 + 5 / 1e6 * 2.0)
        self.assertEqual(req["path"], "/v1/chat/completions")
        self.assertEqual(req["headers"]["authorization"], f"Bearer {FAKE}")
        self.assertEqual(req["body"]["messages"][0], {"role": "system", "content": "sys"})

    def test_anthropic(self):
        with StubServer() as srv:
            c = complete(MSG, system="sys", settings=self._settings("anthropic", srv.url, "anthropic"), lab_dir=self.lab)
            req = _Stub.seen[0]
        self.assertEqual(c.text, "hi from anthropic")
        self.assertEqual((c.input_tokens, c.output_tokens), (12, 6))
        self.assertEqual(req["path"], "/v1/messages")
        self.assertEqual(req["headers"]["x-api-key"], FAKE)
        self.assertEqual(req["headers"]["anthropic-version"], "2023-06-01")
        self.assertEqual(req["body"]["system"], "sys")
        self.assertNotIn("authorization", req["headers"])

    def test_local_provider_needs_no_key_and_costs_zero(self):
        with StubServer() as srv:
            s = self._settings("ollama", srv.url, "openai", key="")
            c = complete(MSG, settings=s, lab_dir=self.lab)
            self.assertNotIn("authorization", _Stub.seen[0]["headers"])
        self.assertEqual(c.cost_usd, 0.0)

    def test_plain_language_errors(self):
        for status, phrase in [(401, "key is missing, invalid or expired"), (429, "Rate limited"), (402, "payment is required")]:
            with StubServer() as srv:
                _Stub.status = status
                with self.assertRaises(ProviderError) as cm:
                    complete(MSG, settings=self._settings("openai", srv.url, "openai"), lab_dir=self.lab)
            self.assertIn(phrase, str(cm.exception))
            self.assertNotIn(FAKE, str(cm.exception))

    def test_spend_stop_messages_per_provider(self):
        cases = [
            ("openai", "openai", 429, {"error": {"code": "project_spend_limit_exceeded", "message": "x"}}, "project hard spend limit"),
            ("openai", "openai", 429, {"error": {"code": "credit_balance_exhausted"}}, "prepaid OpenAI credit"),
            ("anthropic", "anthropic", 400, {"type": "error", "error": {"type": "invalid_request_error",
             "message": "You have reached your specified API usage limits."}}, "spend limit you set"),
            ("anthropic", "anthropic", 429, {"type": "error", "error": {"type": "rate_limit_error", "message": "x",
             "details": {"error_code": "enforced_spend_limit_reached"}}}, "usage tier's monthly spend cap"),
            ("openrouter", "openai", 403, {"error": {"code": 403, "message": "x",
             "metadata": {"limit_source": "openrouter_key_limit"}}}, "key's own credit limit"),
            ("openrouter", "openai", 402, {"error": {"code": 402, "message": "x"}}, "credits are used up"),
            ("gemini", "openai", 402, {"error": {"code": 402, "message": "x"}}, "prepay balance hit $0"),
            ("gemini", "openai", 429, [{"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "x"}}], "RESOURCE_EXHAUSTED"),
        ]
        for provider, style, status, payload, phrase in cases:
            with StubServer() as srv:
                _Stub.status, _Stub.error_payload = status, payload
                with self.assertRaises(ProviderError) as cm:
                    complete(MSG, settings=self._settings(provider, srv.url, style), lab_dir=self.lab)
            self.assertIn(phrase, str(cm.exception), provider)

    def test_plain_429_is_not_called_a_spend_stop(self):
        with StubServer() as srv:
            _Stub.status, _Stub.error_payload = 429, {"error": {"code": "rate_limit_exceeded", "message": "slow down"}}
            with self.assertRaises(ProviderError) as cm:
                complete(MSG, settings=self._settings("openai", srv.url, "openai"), lab_dir=self.lab)
        self.assertFalse(cm.exception.spend_stop)
        self.assertIn("Rate limited", str(cm.exception))

    def test_reasoning_effort_sent_only_where_supported(self):
        for provider, key, expect in (("openai", "reasoning_effort", "low"), ("openrouter", "reasoning", {"effort": "low"})):
            with StubServer() as srv:
                s = self._settings(provider, srv.url, "openai")
                s.reasoning_effort = "low"
                complete(MSG, settings=s, lab_dir=self.lab)
                self.assertEqual(_Stub.seen[0]["body"][key], expect)
        with StubServer() as srv:
            s = self._settings("ollama", srv.url, "openai", key="")
            s.reasoning_effort = "low"
            complete(MSG, settings=s, lab_dir=self.lab)
            self.assertNotIn("reasoning_effort", _Stub.seen[0]["body"])

    def test_long_context_tier(self):
        from labkit.pricing import estimate_cost

        prices = {"m": {"input_per_mtok": 0.1, "output_per_mtok": 0.5,
                        "above": {"input_tokens": 272000, "input_per_mtok": 0.2, "output_per_mtok": 0.75}}}
        self.assertAlmostEqual(estimate_cost(prices, "m", 272000, 1000), (272000 * 0.1 + 1000 * 0.5) / 1e6)
        self.assertAlmostEqual(estimate_cost(prices, "m", 272001, 1000), (272001 * 0.2 + 1000 * 0.75) / 1e6)

    # ---- labkit 1.3: reasoning map, reasoning tokens, native tools

    def test_reasoning_map_per_route(self):
        cases = [
            ("openai", "openai", "", "gpt-6-luna", "/v1/chat/completions", {"reasoning_effort": "low"}),
            ("openai", "openai", "responses", "gpt-6.1-terra", "/v1/responses", {"reasoning": {"effort": "low"}}),
            ("anthropic", "anthropic", "", "claude-haiku-5-5", "/v1/messages",
             {"output_config": {"effort": "low"}, "thinking": {"type": "disabled"}}),
            ("anthropic", "anthropic", "", "claude-sonnet-5-5", "/v1/messages",
             {"output_config": {"effort": "low"}, "thinking": {"type": "between_tools"}}),
            ("gemini", "gemini", "native", "gemini-3.5-flash-lite", "/v1/models/gemini-3.5-flash-lite:generateContent",
             {"generationConfig": {"maxOutputTokens": 256, "temperature": 0.3, "thinkingConfig": {"thinkingLevel": "MINIMAL"}}}),
            ("gemini", "gemini", "native", "gemini-4-hydrogen", "/v1/models/gemini-4-hydrogen:generateContent",
             {"generationConfig": {"maxOutputTokens": 256, "temperature": 0.3, "thinkingConfig": {"thinkingLevel": "LOW"}}}),
            ("gemini", "openai", "openai", "gemini-4-hydrogen", "/v1/chat/completions", {"reasoning_effort": "low"}),
            ("openrouter", "openai", "", "anthropic/claude-sonnet-5.5", "/v1/chat/completions", {"reasoning": {"effort": "low"}}),
            ("openrouter", "openai", "", "google/gemini-3.5-flash-lite", "/v1/chat/completions", {"reasoning": {"effort": "minimal"}}),
        ]
        for provider, style, api, model, path, expect in cases:
            with StubServer() as srv:
                s = self._settings(provider, srv.url, style, model=model)
                s.api = api
                complete(MSG, temperature=0.3, settings=s, lab_dir=self.lab)
                req = _Stub.seen[0]
            self.assertEqual(req["path"], path, model)
            for k, v in expect.items():
                self.assertEqual(req["body"][k], v, (provider, model, k))
            self.assertNotIn("budget_tokens", json.dumps(req["body"]))
            # sampling params are dropped where the model rejects them with reasoning on
            if model.startswith(("gpt-6", "claude", "anthropic/")):
                self.assertNotIn("temperature", req["body"], model)
        with StubServer() as srv:  # OpenAI chat uses max_completion_tokens, not the deprecated max_tokens
            complete(MSG, settings=self._settings("openai", srv.url, "openai", model="gpt-6-luna"), lab_dir=self.lab)
            self.assertIn("max_completion_tokens", _Stub.seen[0]["body"])
            self.assertNotIn("max_tokens", _Stub.seen[0]["body"])

    def test_effort_none_keeps_temperature_and_high_effort_drops_thinking_off(self):
        with StubServer() as srv:
            s = self._settings("openai", srv.url, "openai", model="gpt-6-luna")
            s.reasoning_effort = "none"
            complete(MSG, temperature=0.3, settings=s, lab_dir=self.lab)
            self.assertEqual(_Stub.seen[0]["body"]["temperature"], 0.3)
        with StubServer() as srv:
            s = self._settings("anthropic", srv.url, "anthropic", model="claude-haiku-5-5")
            s.reasoning_effort = "xhigh"
            complete(MSG, settings=s, lab_dir=self.lab)
            self.assertNotIn("thinking", _Stub.seen[0]["body"])  # disabled is only valid at high or lower

    def test_rejected_efforts_fail_before_any_call(self):
        bad = [("openrouter", "anthropic/claude-sonnet-5.5", "none"), ("openrouter", "google/gemini-4-hydrogen", "none"),
               ("openrouter", "google/gemini-3.5-flash-lite", "none"), ("openai", "gpt-6-luna", "minimal"),
               ("gemini", "gemini-4-hydrogen", "minimal"), ("gemini", "gemini-3.1-flash-lite", "none")]
        for provider, model, effort in bad:
            s = self._settings(provider, "http://127.0.0.1:9", "gemini" if provider == "gemini" else "openai", model=model)
            s.reasoning_effort = effort
            with self.assertRaises(LabError, msg=(model, effort)):
                complete(MSG, settings=s, lab_dir=self.lab)

    def test_reasoning_tokens_are_read_and_billed(self):
        (self.lab / "pricing.json").write_text(json.dumps({"models": {
            "gemini-4-hydrogen": {"input_per_mtok": 1.0, "output_per_mtok": 10.0}}}))
        with StubServer() as srv:
            s = self._settings("gemini", srv.url, "gemini", model="gemini-4-hydrogen")
            c = complete(MSG, settings=s, lab_dir=self.lab)
        self.assertEqual(c.text, "hi from gemini")  # thought parts are not returned as text
        self.assertEqual((c.output_tokens, c.reasoning_tokens, c.visible_output_tokens), (10, 6, 4))
        self.assertAlmostEqual(c.cost_usd, 14 / 1e6 * 1.0 + 10 / 1e6 * 10.0)
        self.assertEqual(c.reasoning_effort, "low")
        with StubServer() as srv:
            c = complete(MSG, settings=self._settings("openai", srv.url, "openai", model="gpt-6-luna"), lab_dir=self.lab)
        self.assertEqual(c.reasoning_tokens, 3)
        with StubServer() as srv:
            s = self._settings("openai", srv.url, "openai", model="gpt-6-luna")
            s.api = "responses"
            c = complete(MSG, settings=s, lab_dir=self.lab)
        self.assertEqual((c.text, c.reasoning_tokens), ("hi from responses", 4))
        with StubServer() as srv:
            c = complete(MSG, settings=self._settings("anthropic", srv.url, "anthropic", model="claude-haiku-5-5"),
                         lab_dir=self.lab)
        self.assertIsNone(c.reasoning_tokens)  # Anthropic folds thinking into output_tokens

    def test_unknown_model_gets_provider_default(self):
        with StubServer() as srv:
            complete(MSG, settings=self._settings("openai", srv.url, "openai", model="some-new-model"), lab_dir=self.lab)
            self.assertNotIn("reasoning_effort", _Stub.seen[0]["body"])

    def test_tool_round_trip_on_every_route(self):
        tools = [{"name": "get_x", "description": "Get x.", "parameters": {"type": "object",
                  "properties": {"n": {"type": "integer"}}, "required": ["n"]}}]
        routes = [("openai", "openai", "", "gpt-6.1-terra"), ("openrouter", "openai", "", "openai/gpt-6-luna"),
                  ("anthropic", "anthropic", "", "claude-sonnet-5-5"), ("gemini", "gemini", "native", "gemini-4-hydrogen"),
                  ("ollama", "openai", "", "qwen2.5:3b")]
        for provider, style, api, model in routes:
            with StubServer() as srv:
                s = self._settings(provider, srv.url, style, model=model, key="" if provider == "ollama" else FAKE)
                s.api = api
                c1 = complete(MSG, tools=tools, settings=s, lab_dir=self.lab)
                self.assertEqual([(t["name"], t["arguments"]) for t in c1.tool_calls], [("get_x", {"n": 2})], provider)
                history = MSG + [c1.message, {"role": "tool", "tool_call_id": c1.tool_calls[0]["id"],
                                              "name": "get_x", "content": "x=4"}]
                complete(history, tools=tools, settings=s, lab_dir=self.lab)
                first, second = _Stub.seen[0], _Stub.seen[1]
            body = json.dumps(second["body"])
            self.assertIn("x=4", body, provider)
            if provider == "openai":  # auto -> Responses for tools; reasoning items go back unchanged
                self.assertEqual(first["path"], "/v1/responses")
                self.assertEqual(first["body"]["tools"][0]["name"], "get_x")
                self.assertIn('"encrypted_content": "opaque"', body)
                self.assertIn('"function_call_output"', body)
            elif provider == "anthropic":
                self.assertEqual(first["body"]["tools"][0]["input_schema"]["required"], ["n"])
                self.assertIn('"type": "thinking"', body)
                self.assertEqual(second["body"]["messages"][-1]["content"][0]["type"], "tool_result")
            elif provider == "gemini":
                self.assertIn("functionDeclarations", json.dumps(first["body"]))
                self.assertIn('"thoughtSignature": "ts"', body)
                self.assertIn("functionResponse", body)
            else:
                self.assertEqual(first["body"]["tools"][0]["function"]["name"], "get_x")
                self.assertEqual(second["body"]["messages"][-1]["role"], "tool")

    def test_tools_on_chat_completions_follow_model_rules(self):
        tools = [{"name": "get_x", "description": "d", "parameters": {"type": "object", "properties": {}}}]
        for model, effort in (("gpt-6.1-terra", ""), ("gpt-6-luna", "low")):
            s = self._settings("openai", "http://127.0.0.1:9", "openai", model=model)
            s.api, s.reasoning_effort = "chat", effort
            with self.assertRaises(LabError):
                complete(MSG, tools=tools, settings=s, lab_dir=self.lab)
        with StubServer() as srv:
            s = self._settings("openai", srv.url, "openai", model="gpt-6-luna")
            s.api, s.reasoning_effort = "chat", "none"
            c = complete(MSG, tools=tools, settings=s, lab_dir=self.lab)
        self.assertEqual(c.route, "openai-chat")

    def test_tool_calls_record_and_replay(self):
        tools = [{"name": "get_x", "description": "d", "parameters": {"type": "object", "properties": {}}}]
        with StubServer() as srv:
            s = self._settings("ollama", srv.url, "openai", key="", model="qwen2.5:3b")
            s.record = True
            live = complete(MSG, tools=tools, settings=s, lab_dir=self.lab)
        rec = Settings(provider="recorded", lab_dir=self.lab)
        r = complete(MSG, tools=tools, settings=rec, lab_dir=self.lab)
        self.assertEqual(r.tool_calls, live.tool_calls)
        with self.assertRaises(LabError):  # tools are part of the fixture key
            complete(MSG, settings=rec, lab_dir=self.lab)

    def test_provider_state_does_not_change_fixture_key(self):
        from labkit.adapter import request_key

        a = [{"role": "assistant", "content": "x", "_anthropic_content": [{"type": "thinking"}]}]
        self.assertEqual(request_key(a, None, 5), request_key([{"role": "assistant", "content": "x"}], None, 5))

    def test_lab_api_choices(self):
        with tempfile.TemporaryDirectory() as d:
            s = load_settings(d, env={"LAB_PROVIDER": "gemini"})
            self.assertEqual((s.api, s.route()), ("native", "gemini-native"))
            self.assertTrue(s.base_url.endswith("/v1beta"))
            s = load_settings(d, env={"LAB_PROVIDER": "gemini", "LAB_API": "openai"})
            self.assertEqual(s.route(), "gemini-openai")
            self.assertTrue(s.base_url.endswith("/v1beta/openai"))
            s = load_settings(d, env={"LAB_PROVIDER": "openai"})
            self.assertEqual((s.route(), s.route(with_tools=True)), ("openai-chat", "openai-responses"))
            with self.assertRaises(LabError):
                load_settings(d, env={"LAB_PROVIDER": "openai", "LAB_API": "native"})

    def test_lab_reasoning_json_override(self):
        (self.lab / "reasoning.json").write_text(json.dumps({"routes": {"openai-chat": {"models": {
            "m-small": {"efforts": ["low", "high"], "effort": "high"}}}}}))
        with StubServer() as srv:
            complete(MSG, settings=self._settings("openai", srv.url, "openai"), lab_dir=self.lab)
            self.assertEqual(_Stub.seen[0]["body"]["reasoning_effort"], "high")

    def test_missing_key_is_explained(self):
        s = Settings(provider="openai", model="m", base_url="http://127.0.0.1:9", api_key="",
                     key_env="OPENAI_API_KEY", style="openai", lab_dir=self.lab)
        with self.assertRaises(LabError) as cm:
            complete(MSG, settings=s, lab_dir=self.lab)
        self.assertIn("OPENAI_API_KEY", str(cm.exception))

    def test_budget_guard(self):
        s = self._settings("openai", "http://127.0.0.1:9", "openai")
        s.max_usd_per_run = 0.000001
        with self.assertRaises(LabError) as cm:
            complete(MSG, max_tokens=4000, settings=s, lab_dir=self.lab)
        self.assertIn("Budget guard", str(cm.exception))

    def test_record_then_replay(self):
        with StubServer() as srv:
            s = self._settings("openai", srv.url, "openai")
            s.record = True
            live = complete(MSG, settings=s, lab_dir=self.lab)
        self.assertTrue(live.fixture)
        replay = complete(MSG, settings=Settings(provider="recorded", lab_dir=self.lab), lab_dir=self.lab)
        self.assertEqual(replay.text, live.text)
        self.assertEqual(replay.cost_usd, 0.0)
        self.assertNotIn(FAKE, (self.lab / "fixtures" / live.fixture).read_text())

    def test_samples_record_and_replay_in_order(self):
        with StubServer() as srv:
            s = self._settings("openai", srv.url, "openai")
            s.record = True
            for i in range(3):
                complete(MSG, temperature=1.0, sample=i, settings=s, lab_dir=self.lab)
        rec = Settings(provider="recorded", lab_dir=self.lab)
        fx = list((self.lab / "fixtures").glob("*.json"))
        self.assertEqual(len(fx), 1)
        self.assertEqual(len(json.loads(fx[0].read_text())["responses"]), 3)
        self.assertEqual(complete(MSG, temperature=1.0, sample=4, settings=rec, lab_dir=self.lab).text, "hi from openai-style")

    def test_fixture_sets_and_recorded_latency(self):
        with StubServer() as srv:
            s = self._settings("openai", srv.url, "openai")
            s.record, s.fixture_set = True, "model-a"
            live = complete(MSG, settings=s, lab_dir=self.lab)
        self.assertTrue((self.lab / "fixtures" / "model-a" / live.fixture).is_file())
        rec = Settings(provider="recorded", lab_dir=self.lab, fixture_set="model-a")
        r = complete(MSG, settings=rec, lab_dir=self.lab)
        self.assertEqual(r.text, live.text)
        self.assertEqual(r.latency_ms, 0)
        self.assertIsNotNone(r.recorded_latency_ms)
        with self.assertRaises(LabError):
            complete(MSG, settings=Settings(provider="recorded", lab_dir=self.lab), lab_dir=self.lab)
        self.assertEqual(complete(MSG, settings=Settings(provider="recorded", lab_dir=self.lab),
                                  lab_dir=self.lab, fixture_set="model-a").text, live.text)

    def test_budget_steps_tokens_usd(self):
        from labkit import Budget, BudgetExceeded, Completion

        def c(tin, tout, cost=0.0):
            return Completion("x", "p", "m", tin, tout, 0, cost, "live")

        b = Budget(max_steps=2)
        b.step(); b.step()
        with self.assertRaises(BudgetExceeded) as cm:
            b.step()
        self.assertIn("step limit 2", str(cm.exception))
        b = Budget(max_tokens=100)
        b.step(); b.charge(c(50, 10))
        with self.assertRaises(BudgetExceeded):
            b.step(); b.charge(c(50, 10))
        b = Budget(max_usd=0.001, price_as="m-small", lab_dir=self.lab)  # $1/$2 per MTok
        b.step(); b.charge(c(400, 100))  # $0.0006 shadow cost, even though cost_usd is 0
        self.assertAlmostEqual(b.usd, 0.0006)
        with self.assertRaises(BudgetExceeded):
            b.step(); b.charge(c(400, 100))

    def test_record_missing_only_calls_for_new_requests(self):
        with StubServer() as srv:
            s = self._settings("openai", srv.url, "openai")
            s.record = s.record_missing = True
            complete(MSG, settings=s, lab_dir=self.lab)
            complete(MSG, settings=s, lab_dir=self.lab)
            complete([{"role": "user", "content": "new"}], settings=s, lab_dir=self.lab)
            self.assertEqual(len(_Stub.seen), 2)

    def test_temperature_changes_key_only_when_set(self):
        from labkit.adapter import request_key

        self.assertEqual(request_key(MSG, None, 10), request_key(MSG, None, 10, None))
        self.assertNotEqual(request_key(MSG, None, 10, 0.0), request_key(MSG, None, 10, 1.0))

    def test_recorded_missing_fixture(self):
        with self.assertRaises(LabError) as cm:
            complete([{"role": "user", "content": "never recorded"}],
                     settings=Settings(provider="recorded", lab_dir=self.lab), lab_dir=self.lab)
        self.assertIn("No recording", str(cm.exception))


    def test_reference_run_floors_max_tokens_for_hosted_reasoning_models(self):
        """LAB_REFERENCE=1 raises a short max_tokens to the route map floor; qwen/local is unchanged."""
        from labkit.reasoning import reference_max_tokens, load_map

        rmap = load_map()
        self.assertEqual(reference_max_tokens(rmap, "openrouter", "baidu/ernie-5.5-flash-preview:free"), 512)
        self.assertEqual(reference_max_tokens(rmap, "openrouter", "google/gemma-4-31b-it:free"), 512)
        self.assertIsNone(reference_max_tokens(rmap, "openrouter", "qwen2.5:3b"))
        self.assertIsNone(reference_max_tokens(rmap, "local", "qwen2.5:3b"))

        with StubServer() as srv:
            s = self._settings("openrouter", srv.url, "openai", model="baidu/ernie-5.5-flash-preview:free")
            s.reference = True
            complete(MSG, max_tokens=40, settings=s, lab_dir=self.lab)
            self.assertEqual(_Stub.seen[0]["body"]["max_tokens"], 512)
        with StubServer() as srv:
            s = self._settings("openrouter", srv.url, "openai", model="baidu/ernie-5.5-flash-preview:free")
            complete(MSG, max_tokens=40, settings=s, lab_dir=self.lab)
            self.assertEqual(_Stub.seen[0]["body"]["max_tokens"], 40)
        with StubServer() as srv:
            s = self._settings("ollama", srv.url, "openai", key="", model="qwen2.5:3b")
            s.reference = False
            complete(MSG, max_tokens=40, settings=s, lab_dir=self.lab)
            self.assertEqual(_Stub.seen[0]["body"]["max_tokens"], 40)

    def test_reference_replay_falls_back_to_pre_floor_fixture(self):
        from labkit.adapter import request_key, fixtures_dir

        k40 = request_key(MSG, None, 40)
        dest = fixtures_dir(self.lab, "ernie-set")
        dest.mkdir(parents=True)
        (dest / f"{k40}.json").write_text(json.dumps({
            "key": k40,
            "request": {"system": "", "messages": MSG, "max_tokens": 40},
            "response": {"text": "LEGACY", "model": "baidu/ernie-5.5-flash-preview:free",
                         "provider": "openrouter", "input_tokens": 1, "output_tokens": 1, "latency_ms": 1},
        }))
        s = Settings(provider="recorded", model="baidu/ernie-5.5-flash-preview:free",
                     style="recorded", lab_dir=self.lab, reference=True, fixture_set="ernie-set")
        c = complete(MSG, max_tokens=40, settings=s, lab_dir=self.lab, fixture_set="ernie-set")
        self.assertEqual(c.text, "LEGACY")


class ConfigTests(unittest.TestCase):
    def test_dotenv_and_env_precedence(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, ".env").write_text("LAB_PROVIDER=anthropic\nANTHROPIC_API_KEY='abc'\n# c\nLAB_MODEL=m # note\n")
            self.assertEqual(load_dotenv(Path(d, ".env"))["LAB_MODEL"], "m")
            s = load_settings(d, env={})
            self.assertEqual((s.provider, s.api_key, s.style), ("anthropic", "abc", "anthropic"))
            s2 = load_settings(d, env={"LAB_PROVIDER": "recorded"})
            self.assertEqual(s2.provider, "recorded")

    def test_key_hidden_from_repr(self):
        s = Settings(provider="openai", api_key=FAKE)
        self.assertNotIn(FAKE, repr(s))

    def test_unknown_provider(self):
        with self.assertRaises(LabError):
            load_settings(tempfile.gettempdir(), env={"LAB_PROVIDER": "nope"})



    def test_reference_flag_from_env(self):
        with tempfile.TemporaryDirectory() as d:
            s = load_settings(d, env={"LAB_PROVIDER": "openrouter", "LAB_REFERENCE": "1", "LAB_MODEL": "org/model:free"})
            self.assertTrue(s.reference)
            s0 = load_settings(d, env={"LAB_PROVIDER": "openrouter", "LAB_MODEL": "org/model:free"})
            self.assertFalse(s0.reference)

    def test_reference_run_refuses_non_free_openrouter_model(self):
        from labkit.errors import LabError
        from labkit.reference import guard_reference_run

        s = load_settings(tempfile.gettempdir(), env={
            "LAB_PROVIDER": "openrouter",
            "LAB_REFERENCE": "1",
            "LAB_MODEL": "org/paid-model",
        })
        with self.assertRaises(LabError) as ctx:
            guard_reference_run(s)
        msg = str(ctx.exception)
        self.assertIn(":free", msg)
        self.assertIn("refuses", msg)

    def test_reference_run_allows_free_suffix_and_recorded_replay(self):
        from labkit.reference import guard_reference_run

        free = load_settings(tempfile.gettempdir(), env={
            "LAB_PROVIDER": "openrouter",
            "LAB_REFERENCE": "1",
            "LAB_MODEL": "org/model:free",
        })
        guard_reference_run(free)
        replay = load_settings(tempfile.gettempdir(), env={
            "LAB_PROVIDER": "recorded",
            "LAB_REFERENCE": "1",
        })
        guard_reference_run(replay)

    def test_reference_run_refuses_non_openrouter_live_providers(self):
        from labkit.errors import LabError
        from labkit.reference import guard_reference_run

        s = load_settings(tempfile.gettempdir(), env={
            "LAB_PROVIDER": "openai",
            "LAB_REFERENCE": "1",
            "LAB_MODEL": "gpt-4o",
        })
        with self.assertRaises(LabError) as ctx:
            guard_reference_run(s)
        self.assertIn("OpenRouter", str(ctx.exception))

class SmokeAndMeasuredTests(unittest.TestCase):
    """The live smoke test is opt-in: these only check that it refuses and that dry-run sends nothing."""

    LAB = Path(__file__).resolve().parent.parent

    def _run(self, *args, env=None):
        import os
        import subprocess
        import sys

        e = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
        e.update(env or {})
        return subprocess.run([sys.executable, str(self.LAB / "scripts" / "smoke_models.py"), *args],
                              capture_output=True, text=True, env=e, timeout=60)

    def test_smoke_refuses_without_consent_and_in_ci(self):
        self.assertEqual(self._run("--live").returncode, 2)
        self.assertEqual(self._run("--live", "--yes-spend", env={"CI": "true"}).returncode, 2)

    def test_smoke_dry_run_lists_every_route(self):
        r = self._run("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        for route in ("openai-chat", "openai-responses", "anthropic", "gemini-native", "gemini-openai", "openrouter"):
            self.assertIn(route, r.stdout)
        self.assertNotIn("none", [ln.split("effort=")[1].split()[0] for ln in r.stdout.splitlines() if "effort=" in ln])

    def test_measured_averages_include_reasoning(self):
        from labkit.runlog import measured

        with tempfile.TemporaryDirectory() as d:
            Path(d, "runs").mkdir()
            rows = [{"ok": True, "mode": "live", "provider": "gemini", "model": "g", "reasoning_effort": "low",
                     "input_tokens": 10, "output_tokens": 30, "reasoning_tokens": 20, "cost_usd": 0.001},
                    {"ok": True, "mode": "live", "provider": "gemini", "model": "g", "reasoning_effort": "low",
                     "input_tokens": 20, "output_tokens": 50, "reasoning_tokens": 40, "cost_usd": 0.003},
                    {"ok": True, "mode": "recorded", "provider": "recorded", "model": "g", "input_tokens": 1, "output_tokens": 1}]
            Path(d, "runs", "runs.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
            m = measured(Path(d))
        self.assertEqual(len(m), 1)
        self.assertEqual((m[0]["calls"], m[0]["avg_output_tokens"], m[0]["avg_reasoning_tokens"]), (2, 40.0, 30.0))
        self.assertAlmostEqual(m[0]["avg_usd_per_call"], 0.002)


if __name__ == "__main__":
    unittest.main()
