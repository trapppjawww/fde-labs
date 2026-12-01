"""Deterministic on-prem model: OpenAI-compatible /v1/chat/completions, $0, no network."""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

from .httpd import LoopbackServer

ORDER_RE = re.compile(r"ORDER_JSON:\s*(\{.*\})", re.S)


def reply_for(prompt: str) -> str:
    match = ORDER_RE.search(prompt or "")
    if not match:
        return "NO ORDER PROVIDED."
    try:
        order = json.loads(match.group(1))
    except json.JSONDecodeError:
        return "NO ORDER PROVIDED."
    oid = order.get("order_id") or "UNKNOWN"
    status = order.get("status") or "unknown"
    eta = order.get("eta")
    if eta:
        return f"{oid} is {status}. ETA {eta}."
    return f"{oid} is {status}."


def make_handler() -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: object) -> None:  # noqa: A003
            return

        def _send(self, code: int, body: dict | str, content_type: str = "application/json") -> None:
            raw = body if isinstance(body, (bytes, bytearray)) else (
                json.dumps(body).encode("utf-8") if not isinstance(body, str) else body.encode("utf-8")
            )
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path in {"/health", "/v1/models"}:
                self._send(200, {"data": [{"id": "onprem-tiny", "object": "model"}]})
                return
            self._send(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except json.JSONDecodeError:
                payload = {}
            if path not in {"/v1/chat/completions", "/chat/completions"}:
                self._send(404, {"error": "not found"})
                return
            messages = payload.get("messages") or []
            prompt = "\n".join(str(m.get("content") or "") for m in messages)
            text = reply_for(prompt)
            self._send(
                200,
                {
                    "id": "cmpl-e3-onprem",
                    "object": "chat.completion",
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
                    "model": payload.get("model") or "onprem-tiny",
                },
            )

    return Handler


def start() -> LoopbackServer:
    return LoopbackServer(make_handler())
