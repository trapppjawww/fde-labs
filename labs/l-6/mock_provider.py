"""A local, OpenAI-compatible mock provider with a project spend limit. $0, no network.

It always answers with the same tool call (so any agent loops), bills tokens at
gpt-6.1-terra prices ($1 in / $5 out per 1M), and once the project's spend passes the
limit it returns what OpenAI returns: HTTP 429 with code project_spend_limit_exceeded.
Like a real provider, it notices AFTER the spend: the call that crosses the limit still
succeeds and is billed. Token counts: about 4 characters per token.

  python mock_provider.py --port 8787 --limit 0.01
  GET /spend -> {"spent_usd": ..., "limit_usd": ..., "calls": ...}
"""

from __future__ import annotations

import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

INPUT_PER_MTOK, OUTPUT_PER_MTOK = 1.0, 5.0
REPLY = '{"tool": "check_status", "args": {"order_id": "O-77"}}'


def count_tokens(messages: list[dict]) -> int:
    return max(1, sum(len(str(m.get("content", ""))) + 8 for m in messages) // 4)


class MockProvider:
    def __init__(self, limit_usd: float = 0.01, port: int = 0):
        self.limit_usd, self.spent_usd, self.calls = limit_usd, 0.0, 0
        self.lock = threading.Lock()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, status, body):
                data = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                with outer.lock:
                    self._send(200, {"spent_usd": round(outer.spent_usd, 6), "limit_usd": outer.limit_usd, "calls": outer.calls})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                with outer.lock:
                    if outer.spent_usd >= outer.limit_usd:
                        return self._send(429, {"error": {"message": "You exceeded your project's spend limit.",
                                                          "type": "insufficient_quota", "code": "project_spend_limit_exceeded"}})
                    tin = count_tokens(body.get("messages", []))
                    tout = len(REPLY) // 4
                    outer.spent_usd += (tin * INPUT_PER_MTOK + tout * OUTPUT_PER_MTOK) / 1e6
                    outer.calls += 1
                self._send(200, {"model": body.get("model", "mock"), "choices": [{"message": {"role": "assistant", "content": REPLY}}],
                                 "usage": {"prompt_tokens": tin, "completion_tokens": tout}})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"

    def __enter__(self):
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--limit", type=float, default=0.01)
    a = ap.parse_args()
    with MockProvider(a.limit, a.port) as m:
        print(f"mock provider at {m.url} (spend limit ${a.limit}); Ctrl-C to stop")
        threading.Event().wait()
