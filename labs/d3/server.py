"""Local demo service (127.0.0.1 only). Keys and webhook secrets stay on the host."""

from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from config import answer, client_leaks, load_version
from labkit.target import load

LAB = Path(__file__).resolve().parent
DEFAULT_SECRET = "d3-webhook-dev"


def _json(handler: BaseHTTPRequestHandler, code: int, body: dict | str) -> None:
    raw = body if isinstance(body, str) else json.dumps(body)
    data = raw.encode("utf-8")
    handler.send_response(code)
    handler.send_header("content-type", "application/json; charset=utf-8")
    handler.send_header("content-length", str(len(data)))
    handler.send_header("cache-control", "no-store")
    handler.end_headers()
    handler.wfile.write(data)


class Demo:
    def __init__(self, target: str, *, limiter=None, release=None, queue=None, secret: str | None = None) -> None:
        self.target = target
        mods = {
            "limiter": load(LAB, "limiter", target=target),
            "release": load(LAB, "release", target=target),
            "queue": load(LAB, "queue", target=target),
            "page": load(LAB, "page", target=target),
            "auth": load(LAB, "auth", target=target),
        }
        self.mods = mods
        self.limiter = limiter or mods["limiter"].RateLimiter(limit=8, window_s=10.0)
        self.release = release or mods["release"].Release(stable="v1")
        self.queue = queue or mods["queue"].JobQueue()
        self.page = mods["page"]
        self.auth = mods["auth"]
        self.secret = secret if secret is not None else os.environ.get("D3_WEBHOOK_SECRET", DEFAULT_SECRET)
        self.httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def client_id(self, handler: BaseHTTPRequestHandler) -> str:
        return (
            handler.headers.get("X-Client-Id")
            or handler.headers.get("X-Forwarded-For")
            or (handler.client_address[0] if handler.client_address else "local")
        )

    def handle_ask(self, body: dict, client: str) -> tuple[int, dict]:
        if not self.limiter.allow(client):
            return 429, {"error": "rate limit exceeded"}
        question = str(body.get("question") or "")
        req_id = str(body.get("id") or question or "anon")
        if hasattr(self.release, "version_for"):
            lane, vid = self.release.version_for(req_id)
        else:
            lane = self.release.pick(req_id)
            vid = self.release.canary if lane == "canary" and getattr(self.release, "canary", None) else self.release.stable
        try:
            version = load_version(vid)
            text = answer(version, question)
            self.release.record(lane, True)
            return 200, {"answer": text, "version": vid, "lane": lane}
        except Exception as e:  # noqa: BLE001
            self.release.record(lane, False)
            return 500, {"error": str(e), "version": vid, "lane": lane}

    def handle_webhook(self, body: dict, provided: str) -> tuple[int, dict]:
        if not self.auth.webhook_allowed(provided, self.secret):
            return 401, {"error": "unauthorized"}
        jid = self.queue.enqueue(body)

        def handler(payload: dict) -> dict:
            # A webhook "job" is: answer a question with the stable version.
            version = load_version(self.release.stable)
            return {"answer": answer(version, str(payload.get("question") or "")), "version": self.release.stable}

        def fallback(payload: dict) -> dict:
            return {"answer": "fallback: please try again later", "version": self.release.stable, "fallback": True}

        job = self.queue.run(jid, handler, retries=3, fallback=fallback)
        return 200, {"id": jid, "status": job["status"], "result": job.get("result"), "attempts": job.get("attempts")}

    def start(self, host: str = "127.0.0.1", port: int = 0) -> str:
        if host not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("the graded demo binds only to localhost")
        demo = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
                return

            def _read_json(self) -> dict:
                n = int(self.headers.get("content-length") or 0)
                raw = self.rfile.read(n) if n else b""
                if not raw:
                    return {}
                try:
                    data = json.loads(raw.decode("utf-8"))
                except json.JSONDecodeError:
                    return {}
                return data if isinstance(data, dict) else {}

            def do_GET(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                if path in {"/", "/index.html"}:
                    html = demo.page.render()
                    data = html.encode("utf-8")
                    self.send_response(200)
                    self.send_header("content-type", "text/html; charset=utf-8")
                    self.send_header("content-length", str(len(data)))
                    self.send_header("cache-control", "no-store")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if path == "/health":
                    body = demo.release.health()
                    _json(self, 200 if body.get("status") == "ok" else 503, body)
                    return
                if path.startswith("/v1/jobs/"):
                    jid = path.rsplit("/", 1)[-1]
                    job = demo.queue.get(jid)
                    if not job:
                        _json(self, 404, {"error": "no such job"})
                    else:
                        _json(self, 200, job)
                    return
                _json(self, 404, {"error": "not found"})

            def do_POST(self) -> None:  # noqa: N802
                path = urlparse(self.path).path
                body = self._read_json()
                if path == "/v1/ask":
                    code, out = demo.handle_ask(body, demo.client_id(self))
                    _json(self, code, out)
                    return
                if path == "/v1/webhook":
                    provided = self.headers.get("X-Webhook-Secret") or self.headers.get("X-Webhook-Signature") or ""
                    code, out = demo.handle_webhook(body, provided)
                    _json(self, code, out)
                    return
                _json(self, 404, {"error": "not found"})

        self.httpd = ThreadingHTTPServer((host, port), Handler)
        self._thread = threading.Thread(target=self.httpd.serve_forever, name="d3-demo", daemon=True)
        self._thread.start()
        return f"http://{host}:{self.httpd.server_port}"

    def stop(self) -> None:
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None


def start_demo(target: str, **kw: Any) -> tuple[Demo, str]:
    demo = Demo(target, **kw)
    return demo, demo.start()
