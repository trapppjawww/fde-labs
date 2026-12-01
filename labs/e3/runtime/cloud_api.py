"""Loopback stand-in for the hosted JSON API the frozen agent was written against."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse

from .httpd import LoopbackServer


def make_handler(orders: list[dict]) -> type[BaseHTTPRequestHandler]:
    by_id = {str(o["order_id"]): o for o in orders}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: object) -> None:  # noqa: A003
            return

        def _send(self, code: int, body: dict | str) -> None:
            raw = json.dumps(body).encode("utf-8") if not isinstance(body, str) else body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            prefix = "/v1/orders/"
            if path.startswith(prefix):
                oid = path[len(prefix):]
                order = by_id.get(oid)
                if not order:
                    self._send(404, {"error": "not found"})
                    return
                self._send(200, order)
                return
            self._send(404, {"error": "not found"})

    return Handler


def start(orders: list[dict]) -> LoopbackServer:
    return LoopbackServer(make_handler(orders))
