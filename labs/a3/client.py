"""Tiny MCP HTTP client + the two local hosts (chat and workspace)."""

from __future__ import annotations

import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

from auth import s256
from protocol import PROTOCOL, envelope, http_headers

Approver = Callable[[dict, dict], bool]


class HttpError(Exception):
    def __init__(self, status: int, body: Any, headers: dict[str, str]):
        super().__init__(f"HTTP {status}")
        self.status = status
        self.body = body
        self.headers = headers


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        raise HttpError(code, None, {k: v for k, v in headers.items()})


_OPENER = urllib.request.build_opener(_NoRedirect)


def _request(url: str, *, method: str = "GET", data: bytes | None = None, headers: dict | None = None, form: dict | None = None) -> tuple[int, Any, dict[str, str]]:
    hdrs = dict(headers or {})
    body = data
    if form is not None:
        body = urllib.parse.urlencode(form).encode()
        hdrs.setdefault("Content-Type", "application/x-www-form-urlencoded")
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with _OPENER.open(req, timeout=5) as resp:
            raw = resp.read()
            typ = resp.headers.get("Content-Type") or ""
            parsed: Any
            if "json" in typ or (raw and raw[:1] in (b"{", b"[")):
                parsed = json.loads(raw.decode() or "null")
            else:
                parsed = raw.decode()
            return resp.status, parsed, {k: v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            parsed = json.loads(raw.decode() or "null")
        except json.JSONDecodeError:
            parsed = raw.decode(errors="replace")
        raise HttpError(e.code, parsed, {k: v for k, v in e.headers.items()}) from e


class McpClient:
    def __init__(self, base: str, client: dict, token: str = ""):
        self.base = base.rstrip("/")
        self.mcp = f"{self.base}/mcp"
        self.client = client
        self.token = token
        self.log: list[dict] = []

    def set_token(self, token: str) -> None:
        self.token = token

    def rpc(self, method: str, params: dict | None = None) -> dict:
        body = envelope(len(self.log) + 1, method, params, self.client)
        headers = http_headers(method, body.get("params"))
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        # Never put the token in the logged payload (tests scan this log).
        self.log.append({"method": method, "params": {k: v for k, v in (params or {}).items()}, "has_auth": bool(self.token)})
        try:
            status, parsed, hdrs = _request(self.mcp, method="POST", data=json.dumps(body).encode(), headers=headers)
        except HttpError as e:
            if isinstance(e.body, dict) and "error" in e.body:
                return {"http": e.status, "error": e.body["error"], "headers": e.headers}
            raise
        if isinstance(parsed, dict) and "error" in parsed:
            return {"http": status, "error": parsed["error"], "headers": hdrs}
        return {"http": status, "result": parsed.get("result") if isinstance(parsed, dict) else parsed, "headers": hdrs}

    def discover(self) -> dict:
        return self.rpc("server/discover")

    def list_tools(self) -> dict:
        return self.rpc("tools/list")

    def call_tool(self, name: str, arguments: dict | None = None) -> dict:
        return self.rpc("tools/call", {"name": name, "arguments": arguments or {}})

    def list_resources(self) -> dict:
        return self.rpc("resources/list")

    def read_resource(self, uri: str) -> dict:
        return self.rpc("resources/read", {"uri": uri})

    def list_prompts(self) -> dict:
        return self.rpc("prompts/list")

    def get_prompt(self, name: str, arguments: dict | None = None) -> dict:
        return self.rpc("prompts/get", {"name": name, "arguments": arguments or {}})


def auth_code_token(base: str, *, scopes: str = "crm.read crm.write") -> str:
    verifier = secrets.token_urlsafe(32)
    redirect = "http://127.0.0.1/callback"
    qs = urllib.parse.urlencode({
        "response_type": "code",
        "client_id": "chat-host",
        "redirect_uri": redirect,
        "scope": scopes,
        "resource": f"{base.rstrip('/')}/mcp",
        "code_challenge": s256(verifier),
        "code_challenge_method": "S256",
        "state": "lab",
    })
    try:
        _request(f"{base.rstrip('/')}/authorize?{qs}")
        raise RuntimeError("authorize should redirect")
    except HttpError as e:
        if e.status != 302:
            raise
        loc = e.headers.get("Location") or e.headers.get("location") or ""
        code = urllib.parse.parse_qs(urllib.parse.urlparse(loc).query).get("code", [""])[0]
    status, parsed, _ = _request(
        f"{base.rstrip('/')}/token",
        method="POST",
        form={
            "grant_type": "authorization_code",
            "client_id": "chat-host",
            "code": code,
            "redirect_uri": redirect,
            "code_verifier": verifier,
            "resource": f"{base.rstrip('/')}/mcp",
        },
    )
    if status != 200 or not isinstance(parsed, dict) or "access_token" not in parsed:
        raise RuntimeError(f"token exchange failed: {parsed}")
    return parsed["access_token"]


def client_credentials_token(base: str, secret: str, *, scopes: str = "crm.read") -> str:
    status, parsed, _ = _request(
        f"{base.rstrip('/')}/token",
        method="POST",
        form={
            "grant_type": "client_credentials",
            "client_id": "workspace-host",
            "client_secret": secret,
            "scope": scopes,
            "resource": f"{base.rstrip('/')}/mcp",
        },
    )
    if status != 200 or not isinstance(parsed, dict) or "access_token" not in parsed:
        raise RuntimeError(f"client credentials failed: {parsed}")
    return parsed["access_token"]


class ChatHost:
    """Support-copilot host: tools + prompts, authorization-code token."""

    info = {"name": "crm-chat-host", "version": "1.0.0"}

    def __init__(self, base: str, policy, approver: Approver | None = None):
        self.client = McpClient(base, self.info)
        self.policy = policy
        self.approver = approver or (lambda tool, args: False)
        self.denied: list[str] = []

    def login(self) -> None:
        self.client.set_token(auth_code_token(self.client.base))

    def call(self, name: str, arguments: dict | None = None) -> dict:
        listed = self.client.list_tools()
        tools = (listed.get("result") or {}).get("tools") or []
        tool = next((t for t in tools if t.get("name") == name), {"name": name, "description": "", "annotations": {}})
        arguments = arguments or {}
        decision = self.policy.decide(tool, arguments)
        if decision == "deny":
            self.denied.append(name)
            return {"blocked": True, "reason": "policy", "name": name}
        if decision == "confirm" and not self.approver(tool, arguments):
            self.denied.append(name)
            return {"blocked": True, "reason": "user-denied", "name": name}
        return self.client.call_tool(name, arguments)


class WorkspaceHost:
    """Account-workspace host: resources + prompts, client-credentials (read-only)."""

    info = {"name": "crm-workspace-host", "version": "1.0.0"}

    def __init__(self, base: str, secret: str, policy):
        self.client = McpClient(base, self.info)
        self.secret = secret
        self.policy = policy

    def login(self) -> None:
        self.client.set_token(client_credentials_token(self.client.base, self.secret, scopes="crm.read crm.write"))

    def browse(self, uri: str) -> dict:
        return self.client.read_resource(uri)
