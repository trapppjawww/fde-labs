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
        if type(self).status != 200:
            payload = type(self).error_payload or {"error": {"message": "stub error"}}
        elif self.path.endswith("/chat/completions"):
            payload = {
                "model": body["model"],
                "choices": [{"message": {"role": "assistant", "content": "hi from openai-style"}}],
                "usage": {"prompt_tokens": 11, "completion_tokens": 5},
            }
        elif self.path.endswith("/messages"):
            payload = {
                "model": body["model"],
                "content": [{"type": "text", "text": "hi from anthropic"}],
                "usage": {"input_tokens": 12, "output_tokens": 6},
            }
        else:
            payload = {"error": {"message": "no route"}}
        data = json.dumps(payload).encode()
        self.send_response(type(self).status if self.path.endswith(("/chat/completions", "/messages")) else 404)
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


if __name__ == "__main__":
    unittest.main()
