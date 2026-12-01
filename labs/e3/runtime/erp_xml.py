"""Legacy plant ERP: serves a full XML export, not a JSON get-by-id API."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

from .httpd import LoopbackServer


def make_handler(export_path: Path) -> type[BaseHTTPRequestHandler]:
    payload = Path(export_path).read_bytes()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: object) -> None:  # noqa: A003
            return

        def _send(self, code: int, body: bytes, content_type: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path.rstrip("/") or "/"
            if path in {"/export", "/export.xml", "/"}:
                self._send(200, payload, "application/xml; charset=utf-8")
                return
            self._send(404, b"not found", "text/plain")

    return Handler


def start(export_path: Path) -> LoopbackServer:
    return LoopbackServer(make_handler(export_path))
