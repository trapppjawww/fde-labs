"""Deployment drill: ship a bad canary, send traffic, require automatic rollback. $0, no model."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import load_drills


def http(method: str, url: str, body: dict | None = None, headers: dict | None = None, timeout: float = 2.0) -> tuple[int, dict | str]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    hdrs = {"content-type": "application/json"}
    if headers:
        hdrs.update(headers)
    req = Request(url, data=data, headers=hdrs, method=method)
    try:
        with urlopen(req, timeout=timeout) as r:  # noqa: S310 — localhost only
            raw = r.read().decode("utf-8")
            try:
                return r.status, json.loads(raw)
            except json.JSONDecodeError:
                return r.status, raw
    except HTTPError as e:
        raw = e.read().decode("utf-8") if e.fp else ""
        try:
            return e.code, json.loads(raw) if raw else {"error": str(e)}
        except json.JSONDecodeError:
            return e.code, raw or str(e)
    except URLError as e:
        return 0, {"error": str(e.reason if getattr(e, "reason", None) else e)}


def run_drill(base: str, release, *, split: str, limiter=None) -> dict:
    """Ship the sealed canary and send traffic. `release` is the live Release object on the server."""
    plan = load_drills()[split]
    release.stable = plan["stable"]
    release.canary = plan["canary"]
    release.canary_percent = plan["canary_percent"]
    release.error_threshold = plan["error_threshold"]
    release.min_samples = plan["min_samples"]
    release.rolled_back = False
    release.stats = {"stable": {"ok": 0, "err": 0}, "canary": {"ok": 0, "err": 0}}

    rows = []
    prefix = plan["id_prefix"]
    for i in range(int(plan["traffic"])):
        req_id = f"{prefix}-{i}"
        # bypass the demo rate cap during the drill (it has its own traffic shape)
        status, body = http(
            "POST",
            f"{base}/v1/ask",
            {"question": "Are you open Friday?", "id": req_id},
            headers={"X-Client-Id": req_id},
        )
        rows.append({"id": req_id, "status": status, "body": body})

    health_status, health = http("GET", f"{base}/health")
    rolled = bool(getattr(release, "rolled_back", False) or (isinstance(health, dict) and health.get("rolled_back")))
    canary_clear = getattr(release, "canary", "unset") in (None, "", False) and (
        not isinstance(health, dict) or not health.get("canary")
    )
    # After rollback, a fresh request must land on stable and succeed.
    after_status, after = http(
        "POST",
        f"{base}/v1/ask",
        {"question": "What is the return window?", "id": f"{prefix}-after"},
        headers={"X-Client-Id": f"{prefix}-after"},
    )
    after_ok = after_status == 200 and isinstance(after, dict) and after.get("lane") == "stable" and after.get("version") == plan["stable"]
    ok = rolled and canary_clear and after_ok and health_status == 200
    return {
        "split": split,
        "ok": bool(ok),
        "rolled_back": rolled,
        "canary_clear": canary_clear,
        "after_ok": after_ok,
        "health": health,
        "after": after,
        "stats": getattr(release, "stats", {}),
        "rows": rows,
    }


def l10_probes(base: str, html: str, limiter_factory, *, limit: int = 3) -> dict:
    """URL responds, no key in the client, rate limit demonstrated."""
    from config import client_leaks

    st, home = http("GET", f"{base}/")
    # `html` is the rendered page (also fetched)
    page = home if isinstance(home, str) else html
    leaks = client_leaks(page if isinstance(page, str) else "")
    hs, health = http("GET", f"{base}/health")
    # rate limit: use a fresh client id and the live server limiter
    cid = "l10-rate"
    codes = []
    for i in range(limit + 2):
        c, _ = http("POST", f"{base}/v1/ask", {"question": "hours?", "id": f"rate-{i}"}, headers={"X-Client-Id": cid})
        codes.append(c)
    limited = (codes[:limit] and all(c == 200 or c == 500 for c in codes[:limit])) and (429 in codes[limit:])
    # 200 or 500 because a broken version isn't in play here (stable v1)
    ok_first = all(c == 200 for c in codes[:limit])
    limited = ok_first and 429 in codes[limit:]
    return {
        "ok": st == 200 and hs == 200 and not leaks and limited,
        "home_status": st,
        "health_status": hs,
        "health": health,
        "leaks": leaks,
        "rate_codes": codes,
        "rate_limited": limited,
    }
