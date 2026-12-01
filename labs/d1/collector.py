"""A tiny OTLP/HTTP JSON collector on 127.0.0.1. Phoenix and Langfuse speak this protocol;
this one just writes whatever it accepted to a file, so L.8 can be graded offline at $0.

  python l8_export.py        # starts this, posts runs/traces.json, stops it
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Collector:
    def __init__(self, path: Path, host: str = "127.0.0.1", port: int = 0):
        self.path = Path(path)
        self.bodies: list[dict] = []
        self.requests: list[dict] = []
        this = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(n) if n else b""
                auth = self.headers.get("Authorization", "")
                this.requests.append({"path": self.path, "content_type": self.headers.get("Content-Type", ""),
                                      "authorization_present": bool(auth),
                                      "auth_preview": (auth[:6] + "…" if auth else "")})
                try:
                    body = json.loads(raw) if raw else {}
                except ValueError:
                    self.send_response(400)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                this.bodies.append(body)
                this.path.parent.mkdir(parents=True, exist_ok=True)
                this.path.write_text(json.dumps({"requests": this.requests, "bodies": this.bodies}, indent=1) + "\n")
                reply = b'{"partialSuccess": {}}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)

        self._httpd = ThreadingHTTPServer((host, port), H)
        self._httpd.daemon_threads = True
        self.url = f"http://{host}:{self._httpd.server_port}/v1/traces"

    def __enter__(self):
        threading.Thread(target=self._httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._httpd.shutdown()
        self._httpd.server_close()
