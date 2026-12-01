"""A local mock of OpenAI-compatible and Anthropic chat APIs with fault injection. $0, no network.

    with MockServer() as srv:
        srv.plan("/v1/chat/completions", [(429, {"Retry-After": "2"}), "ok"])
        client = ChatClient(srv.url, style="openai")

Plan items: "ok" | "malformed" | "badschema" | ("slow", seconds) | (status, headers_dict)
Requests are recorded in srv.requests; srv.max_in_flight tracks concurrency.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class _Handler(BaseHTTPRequestHandler):
    server: "_Server"

    def log_message(self, *a):
        pass

    def do_POST(self):  # noqa: N802
        srv = self.server
        with srv.lock:
            srv.in_flight += 1
            srv.max_in_flight = max(srv.max_in_flight, srv.in_flight)
            queue = srv.plans.get(self.path, [])
            item = queue.pop(0) if queue else "ok"
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            srv.requests.append({"path": self.path, "headers": {k.lower(): v for k, v in self.headers.items()}, "body": body})
            time.sleep(srv.base_delay)
            if isinstance(item, tuple) and item[0] == "slow":
                time.sleep(item[1])
                item = "ok"
            if isinstance(item, tuple):
                status, headers = item
                self._send(status, {"error": {"message": f"injected {status}"}}, headers)
            elif item == "malformed":
                self._raw(200, b"{not json")
            elif item == "badschema":
                self._send(200, {"choices": [], "unexpected": True} if "chat" in self.path else {"content": "nope"})
            else:
                self._send(200, self._ok(body))
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            with srv.lock:
                srv.in_flight -= 1

    def _ok(self, body: dict) -> dict:
        user = body.get("messages", [{}])[-1].get("content", "")
        if self.path.endswith("/chat/completions"):
            return {"model": body.get("model"), "choices": [{"message": {"role": "assistant", "content": f"echo: {user}"}}],
                    "usage": {"prompt_tokens": 7, "completion_tokens": 3}}
        return {"model": body.get("model"), "content": [{"type": "text", "text": f"echo: {user}"}],
                "usage": {"input_tokens": 8, "output_tokens": 4}}

    def _send(self, status: int, payload: dict, headers: dict | None = None):
        self._raw(status, json.dumps(payload).encode(), headers)

    def _raw(self, status: int, data: bytes, headers: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)


class _Server(ThreadingHTTPServer):
    daemon_threads = True


class MockServer:
    def __init__(self, base_delay: float = 0.0):
        self.base_delay = base_delay

    def __enter__(self) -> "MockServer":
        self.httpd = _Server(("127.0.0.1", 0), _Handler)
        self.httpd.lock = threading.Lock()
        self.httpd.plans, self.httpd.requests = {}, []
        self.httpd.in_flight = self.httpd.max_in_flight = 0
        self.httpd.base_delay = self.base_delay
        self.url = f"http://127.0.0.1:{self.httpd.server_port}/v1"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()

    def plan(self, path: str, items: list) -> None:
        self.httpd.plans[path] = list(items)

    @property
    def requests(self) -> list:
        return self.httpd.requests

    @property
    def max_in_flight(self) -> int:
        return self.httpd.max_in_flight
