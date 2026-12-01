#!/usr/bin/env python3
"""Local annotation UI for the 100-trace C1 set. Standard library only, $0, no internet.

  python annotate.py                 # opens http://127.0.0.1:8760  (saves starter/annotations.json)
  python annotate.py --target solution --port 8760
  python annotate.py --once          # used by tests: start, fetch /, stop
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from corpus import read_jsonl  # noqa: E402
from labkit.target import target_name  # noqa: E402

UI = (LAB / "ui" / "index.html").read_text(encoding="utf-8") if (LAB / "ui" / "index.html").is_file() else ""


def _paths(target: str) -> tuple[Path, Path]:
    return LAB / "data" / "traces_c1.jsonl", LAB / target / "annotations.json"


class Annotator:
    def __init__(self, target: str, host: str = "127.0.0.1", port: int = 8760):
        self.target = target
        self.traces_path, self.ann_path = _paths(target)
        self.traces = read_jsonl(self.traces_path)
        self.ann_path.parent.mkdir(parents=True, exist_ok=True)
        if self.ann_path.is_file():
            self.annotations = json.loads(self.ann_path.read_text(encoding="utf-8"))
        else:
            self.annotations = {"format": "c1-annotations/1", "target": target, "items": {}}
        this = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def _send(self, status, body, content="application/json"):
                raw = body if isinstance(body, bytes) else (body.encode() if isinstance(body, str)
                                                            else json.dumps(body).encode())
                self.send_response(status)
                self.send_header("Content-Type", content)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                path = urlparse(self.path).path
                if path in ("/", "/index.html"):
                    return self._send(200, this._html(), "text/html; charset=utf-8")
                if path == "/api/traces":
                    return self._send(200, {"traces": this.public_traces(), "annotations": this.annotations})
                if path == "/api/taxonomy":
                    p = LAB / this.target / "taxonomy.json"
                    return self._send(200, json.loads(p.read_text()) if p.is_file() else {"categories": []})
                self._send(404, {"error": "not found"})

            def do_POST(self):
                path = urlparse(self.path).path
                n = int(self.headers.get("Content-Length") or 0)
                try:
                    body = json.loads(self.rfile.read(n) or b"{}")
                except ValueError:
                    return self._send(400, {"error": "invalid json"})
                if path == "/api/annotations":
                    this.annotations.setdefault("items", {})
                    this.annotations["items"].update(body.get("items") or {})
                    this.ann_path.write_text(json.dumps(this.annotations, indent=1) + "\n")
                    return self._send(200, {"ok": True, "n": len(this.annotations["items"])})
                if path == "/api/taxonomy":
                    p = LAB / this.target / "taxonomy.json"
                    p.write_text(json.dumps(body, indent=2) + "\n")
                    return self._send(200, {"ok": True})
                self._send(404, {"error": "not found"})

        self._httpd = ThreadingHTTPServer((host, port), H)
        self._httpd.daemon_threads = True
        self.url = f"http://{host}:{self._httpd.server_port}/"

    def public_traces(self) -> list[dict]:
        """Drop nothing the annotator needs, but never include expert labels."""
        out = []
        for t in self.traces:
            out.append({k: t[k] for k in ("id", "request", "answer", "tools_called", "tool_results",
                                          "spans", "source", "collected_at", "version") if k in t})
        return out

    def _html(self) -> str:
        return (LAB / "ui" / "index.html").read_text(encoding="utf-8")

    def __enter__(self):
        threading.Thread(target=self._httpd.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        return self

    def __exit__(self, *exc):
        self._httpd.shutdown()
        self._httpd.server_close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--port", type=int, default=8760)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--once", action="store_true", help="start, print the URL, wait until killed")
    a = ap.parse_args()
    target = a.target or target_name()
    with Annotator(target, port=a.port) as app:
        print(f"Annotation UI: {app.url}   saving to {app.ann_path.relative_to(LAB)}")
        print("This server is local only. Nothing is sent anywhere. Ctrl+C to stop.")
        if not a.no_browser and not a.once:
            try:
                webbrowser.open(app.url)
            except Exception:  # noqa: BLE001
                pass
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            print("\nstopped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
