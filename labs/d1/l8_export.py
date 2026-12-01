#!/usr/bin/env python3
"""Export traces as OTLP/HTTP JSON to a collector you control (module L.8).

  python l8_export.py                  # start a local collector, post runs/traces.json (or data/incident.json)
  python l8_export.py --file data/incident.json
  D1_OTLP_ENDPOINT=http://127.0.0.1:6006/v1/traces python l8_export.py   # Phoenix, if you have it running
  # Langfuse Cloud (Hobby is free, no card): set LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY,
  # LANGFUSE_HOST=https://cloud.langfuse.com and this script will post to /api/public/otel/v1/traces
  # with Basic auth and x-langfuse-ingestion-version: 4. Optional, never required to pass the lab.

The default path talks only to a collector on 127.0.0.1, writes runs/l8-export.json, and needs no key.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from collector import Collector  # noqa: E402
from otel import Tracer  # noqa: E402


def traces_to_otlp(traces: list[dict], service_name: str = "d1-agent") -> dict:
    """Rebuild a Tracer-like OTLP body from a JSON dump (so you can export incident files too)."""
    from otel import Span, _to_otlp

    spans = []
    for tr in traces:
        for s in tr.get("spans") or []:
            sp = Span(name=s["name"], trace_id=s["trace_id"], span_id=s["span_id"],
                      parent_span_id=s.get("parent_span_id"), kind=s.get("kind") or "INTERNAL",
                      start_ns=int(s.get("start_ns") or 0), end_ns=int(s.get("end_ns") or s.get("start_ns") or 0),
                      status=s.get("status") or "OK", attributes=dict(s.get("attributes") or {}))
            spans.append(sp)
    tracer = Tracer(service_name)
    tracer.spans = spans
    return tracer.export_otlp()


def _endpoint_and_headers() -> tuple[str, dict]:
    if os.environ.get("D1_OTLP_ENDPOINT"):
        return os.environ["D1_OTLP_ENDPOINT"], {}
    pub, sec = os.environ.get("LANGFUSE_PUBLIC_KEY", ""), os.environ.get("LANGFUSE_SECRET_KEY", "")
    if pub and sec:
        host = os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com").rstrip("/")
        token = base64.b64encode(f"{pub}:{sec}".encode()).decode()
        return (f"{host}/api/public/otel/v1/traces",
                {"Authorization": f"Basic {token}", "x-langfuse-ingestion-version": "4"})
    phoenix = os.environ.get("PHOENIX_COLLECTOR_ENDPOINT", "")
    if phoenix:
        url = phoenix if phoenix.endswith("/v1/traces") else phoenix.rstrip("/") + "/v1/traces"
        headers = {}
        if os.environ.get("PHOENIX_API_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["PHOENIX_API_KEY"]
        return url, headers
    return "", {}


def post(url: str, body: dict, headers: dict | None = None, timeout: float = 5.0) -> int:
    data = json.dumps(body).encode()
    h = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=data, method="POST", headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default=None, help="trace dump to export (default: runs/traces.json, else data/incident.json)")
    a = ap.parse_args()
    path = Path(a.file) if a.file else (
        LAB / "runs" / "traces.json" if (LAB / "runs" / "traces.json").is_file() else LAB / "data" / "incident.json"
    )
    traces = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(traces, dict) and "traces" in traces:
        traces = traces["traces"]
    body = traces_to_otlp(traces)
    url, headers = _endpoint_and_headers()
    used_local = False
    rec = {"format": "l8-export/1", "source": str(path), "endpoint": url, "status": None, "spans": sum(len(t["spans"]) for t in traces)}
    if not url:
        with Collector(LAB / "runs" / "otlp-received.json") as col:
            url, used_local = col.url, True
            rec["endpoint"] = url
            rec["status"] = post(url, body)
    else:
        rec["status"] = post(url, body, headers)
    rec["local_collector"] = used_local
    rec["ok"] = rec["status"] == 200
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "l8-export.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(("posted" if rec["ok"] else "FAILED") + f" {rec['spans']} spans to {url} -> {rec['status']}")
    print("wrote runs/l8-export.json")
    if rec["ok"] and used_local:
        print("This was the local collector. To view the same export in a UI, start Phoenix or sign up for")
        print("Langfuse Hobby (free, no card) and rerun with the environment variables in the README.")
    return 0 if rec["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
