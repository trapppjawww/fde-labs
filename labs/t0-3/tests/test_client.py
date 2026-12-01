"""t0-3 graded tests. Each test name starts with the skill it checks (see diagnostic.py)."""

import asyncio
import unittest
from pathlib import Path

from labkit.target import load
from mock_server import MockServer

LAB = Path(__file__).resolve().parent.parent
mod = load(LAB, "client")
ChatClient, ClientError = mod.ChatClient, mod.ClientError
FAKE = "test-not-a-real-key"
CHAT, MSGS = "/v1/chat/completions", "/v1/messages"


class Sleeps:
    def __init__(self):
        self.calls = []

    def __call__(self, s):
        self.calls.append(s)


def client(srv, style="openai", **kw):
    kw.setdefault("sleep", Sleeps())
    return ChatClient(srv.url, style=style, api_key=FAKE, **kw)


class DiagnosticTests(unittest.TestCase):
    def test_http_openai_request_shape(self):
        with MockServer() as srv:
            r = client(srv).complete("hello", system="be brief")
            req = srv.requests[0]
        self.assertEqual(req["path"], CHAT)
        self.assertEqual(req["headers"]["authorization"], f"Bearer {FAKE}")
        self.assertEqual(req["body"]["messages"][0], {"role": "system", "content": "be brief"})
        self.assertEqual(req["body"]["messages"][-1], {"role": "user", "content": "hello"})
        self.assertEqual((r["text"], r["input_tokens"], r["output_tokens"], r["attempts"]), ("echo: hello", 7, 3, 1))

    def test_http_anthropic_request_shape(self):
        with MockServer() as srv:
            r = client(srv, "anthropic").complete("hi", system="be brief", max_tokens=32)
            req = srv.requests[0]
        self.assertEqual(req["path"], MSGS)
        self.assertEqual(req["headers"]["x-api-key"], FAKE)
        self.assertEqual(req["headers"]["anthropic-version"], "2023-06-01")
        self.assertEqual(req["body"]["system"], "be brief")
        self.assertEqual(req["body"]["max_tokens"], 32)
        self.assertNotIn("authorization", req["headers"])
        self.assertEqual((r["text"], r["input_tokens"], r["output_tokens"]), ("echo: hi", 8, 4))

    def test_retries_on_429_and_5xx(self):
        with MockServer() as srv:
            srv.plan(CHAT, [(429, {}), (503, {}), (500, {}), "ok"])
            r = client(srv).complete("x")
        self.assertEqual(r["attempts"], 4)

    def test_retries_give_up_after_max(self):
        with MockServer() as srv:
            srv.plan(CHAT, [(503, {})] * 10)
            with self.assertRaises(ClientError) as cm:
                client(srv, max_retries=2).complete("x")
            self.assertEqual(len(srv.requests), 3)
        self.assertEqual(cm.exception.status, 503)

    def test_retries_no_retry_on_4xx(self):
        for status in (400, 401, 403, 404):
            with MockServer() as srv:
                srv.plan(CHAT, [(status, {}), "ok"])
                with self.assertRaises(ClientError) as cm:
                    client(srv).complete("x")
                self.assertEqual(len(srv.requests), 1, f"retried a {status}")
            self.assertEqual(cm.exception.status, status)

    def test_retries_exponential_backoff(self):
        sl = Sleeps()
        with MockServer() as srv:
            srv.plan(CHAT, [(500, {})] * 3 + ["ok"])
            client(srv, sleep=sl, backoff_base=1.0).complete("x")
        self.assertEqual(len(sl.calls), 3)
        for i, s in enumerate(sl.calls):
            self.assertGreaterEqual(s, 2 ** i)
            self.assertLessEqual(s, 2 ** i + 1.0 + 1e-9)

    def test_retries_honour_retry_after(self):
        sl = Sleeps()
        with MockServer() as srv:
            srv.plan(CHAT, [(429, {"Retry-After": "7"}), "ok"])
            client(srv, sleep=sl, backoff_base=0.1).complete("x")
        self.assertGreaterEqual(sl.calls[0], 7)

    def test_retries_on_timeout(self):
        with MockServer() as srv:
            srv.plan(CHAT, [("slow", 1.0), "ok"])
            r = client(srv, timeout=0.3).complete("x")
        self.assertEqual(r["attempts"], 2)

    def test_schema_invalid_json_raises(self):
        with MockServer() as srv:
            srv.plan(CHAT, ["malformed", "ok"])
            with self.assertRaises(ClientError) as cm:
                client(srv).complete("x")
            self.assertEqual(len(srv.requests), 1)
        self.assertIsNone(cm.exception.status)

    def test_schema_wrong_shape_raises(self):
        for style, path in (("openai", CHAT), ("anthropic", MSGS)):
            with MockServer() as srv:
                srv.plan(path, ["badschema"])
                with self.assertRaises(ClientError):
                    client(srv, style).complete("x")

    def test_async_order_and_concurrency_limit(self):
        with MockServer(base_delay=0.15) as srv:
            prompts = [f"p{i}" for i in range(8)]
            out = asyncio.run(client(srv).complete_many(prompts, concurrency=3))
            peak = srv.max_in_flight
        self.assertEqual([o["text"] for o in out], [f"echo: {p}" for p in prompts])
        self.assertLessEqual(peak, 3)
        self.assertGreaterEqual(peak, 2, "requests should actually run concurrently")

    def test_security_key_never_in_errors(self):
        with MockServer() as srv:
            srv.plan(CHAT, [(401, {})])
            with self.assertRaises(ClientError) as cm:
                client(srv).complete("x")
        self.assertNotIn(FAKE, str(cm.exception))


if __name__ == "__main__":
    unittest.main()
