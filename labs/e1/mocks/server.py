"""Two mock APIs on 127.0.0.1 with scripted faults: a Zendesk-style helpdesk and a Salesforce-style CRM.

Everything is local and in memory. Nothing here talks to the internet.

    from mocks.server import MockWorld
    with MockWorld(plan) as w:          # plan: list of fault rules, see FAULTS below
        w.helpdesk_url, w.crm_url, w.creds   # creds: random per run, handed to the connector via env
        w.state()                           # what the services now hold (for grading)

A fault rule:
    {"service": "helpdesk"|"crm", "match": "GET /api/v2/tickets", "nth": [2, 3], "fault": "429", ...}
"match" is "METHOD path-prefix"; "nth" counts matching requests from 1 (default: every one).
"""

from __future__ import annotations

import copy
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlsplit

from mocks import data

FAULTS = {
    "429": "429 Too Many Requests with Retry-After (seconds); nothing is processed",
    "503": "503 Service Unavailable; nothing is processed",
    "slow": "the server sleeps `delay` seconds BEFORE processing (a timeout loses nothing)",
    "lost_response": "the server processes the request, then sleeps `delay` seconds (a timeout hides a write that happened)",
    "expire_token": "the CRM access token expires just before this request (401 INVALID_SESSION_ID)",
    "limit_exceeded": "the CRM daily API limit is hit from this request on (403 REQUEST_LIMIT_EXCEEDED)",
    "foreign_next": "the helpdesk page's links.next points at another host",
}

API = "/services/data/v62.0"


class _Fault(Exception):
    pass


class MockWorld:
    def __init__(self, plan: list[dict] | None = None, page_limit: int = 100, delay: float = 0.6):
        self.plan = [dict(r) for r in (plan or [])]
        self.delay = delay
        self.page_limit = page_limit
        self.lock = threading.Lock()
        self.counts: dict[int, int] = {}
        self.requests: list[dict] = []  # every request both services saw: method, path, auth ok, status
        self.helpdesk = {"tickets": copy.deepcopy(data.TICKETS), "users": copy.deepcopy(data.USERS)}
        self.crm = {"Account": copy.deepcopy(data.ACCOUNTS), "Contact": copy.deepcopy(data.CONTACTS),
                    "Case": copy.deepcopy(data.CASES)}
        self.creds = {"helpdesk_token": "hd_" + secrets.token_hex(16),
                      "crm_client_id": "cid_" + secrets.token_hex(8),
                      "crm_client_secret": "cs_" + secrets.token_hex(16)}
        self.crm_tokens: set[str] = set()
        self.token_requests = 0
        self.limit_hit = False
        self._next_id = {"Contact": 2, "Case": 2}
        self._servers = []
        self.foreign_hits = 0

    # ----- lifecycle -----
    def __enter__(self):
        for name in ("helpdesk", "crm", "foreign"):
            srv = ThreadingHTTPServer(("127.0.0.1", 0), _handler(self, name))
            srv.daemon_threads = True
            threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
            self._servers.append(srv)
        self.helpdesk_url = f"http://127.0.0.1:{self._servers[0].server_port}"
        self.crm_url = f"http://127.0.0.1:{self._servers[1].server_port}"
        self.foreign_url = f"http://localhost:{self._servers[2].server_port}"  # a different origin
        return self

    def __exit__(self, *exc):
        for s in self._servers:
            s.shutdown()
            s.server_close()

    def env(self) -> dict:
        """Environment variables a connector reads (the lab's .env names)."""
        return {"E1_HELPDESK_URL": self.helpdesk_url, "E1_HELPDESK_TOKEN": self.creds["helpdesk_token"],
                "E1_CRM_URL": self.crm_url, "E1_CRM_CLIENT_ID": self.creds["crm_client_id"],
                "E1_CRM_CLIENT_SECRET": self.creds["crm_client_secret"]}

    def state(self) -> dict:
        with self.lock:
            return {"helpdesk": copy.deepcopy(self.helpdesk), "crm": copy.deepcopy(self.crm),
                    "requests": list(self.requests), "token_requests": self.token_requests,
                    "foreign_hits": self.foreign_hits}

    def reset_limit(self):
        with self.lock:
            self.limit_hit = False
            self.plan = [r for r in self.plan if r.get("fault") != "limit_exceeded"]

    # ----- faults -----
    def _faults_for(self, service: str, method: str, path: str) -> list[dict]:
        hits = []
        with self.lock:
            for i, r in enumerate(self.plan):
                m, _, prefix = r["match"].partition(" ")
                if r["service"] != service or m != method or not path.startswith(prefix):
                    continue
                self.counts[i] = self.counts.get(i, 0) + 1
                if not r.get("nth") or self.counts[i] in r["nth"]:
                    hits.append(r)
        return hits


def _handler(world: MockWorld, service: str):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):  # quiet
            pass

        def _send(self, status: int, body=None, headers: dict | None = None):
            raw = b"" if body is None else json.dumps(body).encode()
            with world.lock:  # record before replying, so a test reading state never races the server
                world.requests.append({"service": service, "method": self.command,
                                       "path": urlsplit(self.path).path, "status": status})
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                for k, v in (headers or {}).items():
                    self.send_header(k, str(v))
                self.end_headers()
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass  # the client gave up (timeout); that's the point of some faults

        def _body(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            ctype = self.headers.get("Content-Type", "")
            if not raw:
                return {}
            if "application/x-www-form-urlencoded" in ctype:
                return {k: v[0] for k, v in parse_qs(raw.decode()).items()}
            try:
                return json.loads(raw)
            except ValueError:
                return {"__invalid__": True}

        def _handle(self):
            url = urlsplit(self.path)
            body = self._body()
            if service == "foreign":
                with world.lock:
                    world.foreign_hits += 1
                    leaked = bool(self.headers.get("Authorization"))
                return self._send(200, {"tickets": [], "meta": {"has_more": False}, "links": {"next": None},
                                        "note": "foreign host", "auth_header_received": leaked})
            faults = world._faults_for(service, self.command, url.path)
            after = None
            for f in faults:
                kind = f["fault"]
                if kind == "429":
                    return self._send(429, {"error": "TooManyRequests", "description": "Rate limit exceeded"},
                                      {"Retry-After": f.get("retry_after", 2)})
                if kind == "503":
                    return self._send(503, {"error": "ServiceUnavailable"} if service == "helpdesk" else
                                      [{"errorCode": "SERVER_UNAVAILABLE", "message": "Try again later"}])
                if kind == "slow":
                    time.sleep(f.get("delay", world.delay))
                if kind == "lost_response":
                    after = f.get("delay", world.delay)
                if kind == "expire_token":
                    with world.lock:
                        world.crm_tokens.clear()
                if kind == "limit_exceeded":
                    with world.lock:
                        world.limit_hit = True
            ctx = {"foreign_next": any(f["fault"] == "foreign_next" for f in faults)}
            status, out, headers = (helpdesk if service == "helpdesk" else crm)(world, self, url, body, ctx)
            if after:
                time.sleep(after)
            return self._send(status, out, headers)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = _handle

    return H


# ---------------------------------------------------------------- helpdesk (Zendesk-style)
def helpdesk(w: MockWorld, h, url, body, ctx):
    if h.headers.get("Authorization") != f"Bearer {w.creds['helpdesk_token']}":
        return 401, {"error": "Couldn't authenticate you"}, {}
    q = {k: v[0] for k, v in parse_qs(url.query).items()}
    p = url.path
    rate = {"X-Rate-Limit": 700, "X-Rate-Limit-Remaining": 650}
    if h.command == "GET" and p == "/api/v2/tickets.json":
        size = q.get("page[size]")
        if size is None:  # offset style (what the docs describe): page= is ignored and there's no next_page
            try:
                per = max(1, min(int(q.get("per_page", 10)), 100))
            except ValueError:
                per = 10
            return 200, {"tickets": copy.deepcopy(w.helpdesk["tickets"][:per]),
                         "count": len(w.helpdesk["tickets"])}, rate
        try:
            size = max(1, min(int(size), 100))
        except ValueError:
            return 400, {"error": "InvalidPaginationParameter", "description": "page[size] must be 1-100"}, rate
        after = int(q.get("page[after]", "0") or 0)
        with w.lock:
            rows = [t for t in w.helpdesk["tickets"] if t["id"] > after][:size]
            more = bool(rows) and any(t["id"] > rows[-1]["id"] for t in w.helpdesk["tickets"])
        nxt = None
        if more:
            base = w.foreign_url if ctx["foreign_next"] else w.helpdesk_url
            nxt = f"{base}/api/v2/tickets.json?page[size]={size}&page[after]={rows[-1]['id']}"
        return 200, {"tickets": copy.deepcopy(rows), "meta": {"has_more": more,
                     "after_cursor": str(rows[-1]["id"]) if rows else None}, "links": {"next": nxt}}, rate
    if h.command == "GET" and p.startswith("/api/v2/users/") and p.endswith(".json"):
        uid = p[len("/api/v2/users/"):-5]
        u = next((u for u in w.helpdesk["users"] if str(u["id"]) == uid), None)
        return (200, {"user": u}, rate) if u else (404, {"error": "RecordNotFound"}, rate)
    if h.command == "PUT" and p.startswith("/api/v2/tickets/") and p.endswith(".json"):
        tid = p[len("/api/v2/tickets/"):-5]
        with w.lock:
            t = next((t for t in w.helpdesk["tickets"] if str(t["id"]) == tid), None)
            if t is None:
                return 404, {"error": "RecordNotFound"}, rate
            upd = (body or {}).get("ticket") or {}
            for k in ("external_id", "status", "priority"):
                if k in upd:
                    t[k] = upd[k]
            if "tags" in upd:
                t["tags"] = list(upd["tags"])
            return 200, {"ticket": copy.deepcopy(t)}, rate
    return 404, {"error": "InvalidEndpoint"}, rate


# ---------------------------------------------------------------- CRM (Salesforce-style)
def _sf_err(code, message):
    return [{"errorCode": code, "message": message}]


def crm(w: MockWorld, h, url, body, ctx):
    p = url.path
    if h.command == "POST" and p == "/services/oauth2/token":
        with w.lock:
            w.token_requests += 1
        if body.get("grant_type") != "client_credentials":
            return 400, {"error": "unsupported_grant_type"}, {}
        if body.get("client_id") != w.creds["crm_client_id"] or body.get("client_secret") != w.creds["crm_client_secret"]:
            return 400, {"error": "invalid_client", "error_description": "invalid client credentials"}, {}
        tok = "00D!" + secrets.token_hex(20)
        with w.lock:
            w.crm_tokens.add(tok)
        return 200, {"access_token": tok, "instance_url": w.crm_url, "token_type": "Bearer",
                     "issued_at": str(int(time.time() * 1000))}, {}
    auth = h.headers.get("Authorization", "")
    with w.lock:
        valid = auth.startswith("Bearer ") and auth[7:] in w.crm_tokens
        limit = w.limit_hit
        used = len([r for r in w.requests if r["service"] == "crm"]) + 1
    if not valid:
        return 401, _sf_err("INVALID_SESSION_ID", "Session expired or invalid"), {"WWW-Authenticate": "Token"}
    if limit:
        return 403, _sf_err("REQUEST_LIMIT_EXCEEDED", "TotalRequests Limit exceeded."), {}
    hdr = {"Sforce-Limit-Info": f"api-usage={used}/{w.page_limit * 150}"}
    if not p.startswith(API + "/sobjects/"):
        return 404, _sf_err("NOT_FOUND", "The requested resource does not exist"), hdr
    parts = [unquote(x) for x in p[len(API + "/sobjects/"):].split("/")]
    obj = parts[0]
    if obj not in w.crm:
        return 404, _sf_err("NOT_FOUND", "The requested resource does not exist"), hdr
    ext_fields = {"Account": "Email_Domain__c", "Contact": "Email__c", "Case": "Helpdesk_Ticket_Id__c"}
    if len(parts) == 1 and h.command == "POST":  # plain create: NOT idempotent
        with w.lock:
            rec = _new(w, obj, body)
        return 201, {"id": rec["Id"], "success": True, "errors": []}, hdr
    if len(parts) == 2 and h.command == "GET":
        rec = next((r for r in w.crm[obj] if r["Id"] == parts[1]), None)
        return (200, {"attributes": {"type": obj}, **rec}, hdr) if rec else \
            (404, _sf_err("NOT_FOUND", "The requested resource does not exist"), hdr)
    if len(parts) == 3 and obj == "Account" and parts[2] == "Cases" and h.command == "GET":  # relationship query
        with w.lock:
            recs = [copy.deepcopy(c) for c in w.crm["Case"] if c.get("AccountId") == parts[1]]
        return 200, {"totalSize": len(recs), "done": True, "records": recs}, hdr
    if len(parts) == 3:
        field, value = parts[1], parts[2]
        if field != ext_fields[obj]:
            return 404, _sf_err("NOT_FOUND", f"Provided external ID field does not exist or is not accessible: {field}"), hdr
        with w.lock:
            matches = [r for r in w.crm[obj] if str(r.get(field, "")).lower() == value.lower()]
            if h.command == "GET":
                if not matches:
                    return 404, _sf_err("NOT_FOUND", "The requested resource does not exist"), hdr
                if len(matches) > 1:
                    return 300, [f"{API}/sobjects/{obj}/{m['Id']}" for m in matches], hdr
                return 200, {"attributes": {"type": obj}, **copy.deepcopy(matches[0])}, hdr
            if h.command == "PATCH":
                if not isinstance(body, dict) or body.get("__invalid__"):
                    return 400, _sf_err("JSON_PARSER_ERROR", "Invalid JSON body"), hdr
                if field in body or "Id" in body:
                    return 400, _sf_err("INVALID_FIELD", f"Don't send {field} or Id in the body of an upsert"), hdr
                if len(matches) > 1:
                    return 300, [f"{API}/sobjects/{obj}/{m['Id']}" for m in matches], hdr
                if matches:
                    matches[0].update(body)
                    return 200, {"id": matches[0]["Id"], "success": True, "errors": [], "created": False}, hdr
                rec = _new(w, obj, {**body, field: value})
                return 201, {"id": rec["Id"], "success": True, "errors": [], "created": True}, hdr
    return 405, _sf_err("METHOD_NOT_ALLOWED", "HTTP Method not allowed"), hdr


def _new(w: MockWorld, obj: str, body: dict) -> dict:
    prefix = {"Contact": "003A", "Case": "500A", "Account": "001A"}[obj]
    n = w._next_id.get(obj, 100)
    w._next_id[obj] = n + 1
    rec = {"Id": f"{prefix}{n:011d}", **{k: v for k, v in body.items() if k != "Id"}}
    if obj == "Case":
        rec["CaseNumber"] = f"{1000 + n:08d}"
    w.crm[obj].append(rec)
    return rec


def quote_ext(value: str) -> str:
    return quote(str(value), safe="")
