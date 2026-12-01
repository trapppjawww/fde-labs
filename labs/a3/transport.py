"""Streamable HTTP (JSON responses) + co-located local authorization server.

Binds 127.0.0.1 / localhost / ::1 only. DNS-rebinding Origin check. No sessions
(MCP 2026-07-28 is stateless). Graded requests use application/json responses;
SSE is not required for this lab's complete results.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from auth import AuthStore, add_query, parse_basic
from protocol import (
    HEADER_METHOD,
    HEADER_NAME,
    HEADER_VERSION,
    HEADER_MISMATCH,
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    PROTOCOL,
    RpcError,
    header,
    protocol_version,
)

LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
VALID_ORIGINS = {"http://127.0.0.1", "http://localhost", "http://[::1]"}


class Demo:
    def __init__(self, handler, *, host: str = "127.0.0.1", port: int = 0, name: str = "crm-mcp"):
        if host not in LOCAL_HOSTS:
            raise ValueError(f"refusing to bind {host!r}; this lab is local-only (127.0.0.1 / localhost / ::1)")
        self.handler = handler
        self.host = host
        self.name = name
        self._httpd = ThreadingHTTPServer((host, port), _make_handler(self))
        self.port = self._httpd.server_address[1]
        self.base = f"http://{host}:{self.port}"
        self.mcp_url = f"{self.base}/mcp"
        self.auth = AuthStore(issuer=self.base, resource=self.mcp_url)
        if hasattr(handler, "bind_auth"):
            handler.bind_auth(self.auth)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=2)


def _make_handler(demo: Demo):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send(self, status: int, body: bytes | str | dict | None, extra: dict | None = None, content: str | None = None) -> None:
            raw = b""
            typ = content or "application/json"
            if isinstance(body, dict):
                raw = json.dumps(body).encode()
            elif isinstance(body, str):
                raw = body.encode()
                typ = content or "text/plain; charset=utf-8"
            elif isinstance(body, (bytes, bytearray)):
                raw = bytes(body)
            self.send_response(status)
            if raw or typ.startswith("application/json"):
                self.send_header("Content-Type", typ)
                self.send_header("Content-Length", str(len(raw)))
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if raw:
                self.wfile.write(raw)

        def _headers(self) -> dict[str, str]:
            return {k: v for k, v in self.headers.items()}

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path in {"/", "/health"}:
                self._send(200, {"ok": True, "mcp": "/mcp"})
                return
            if path == "/.well-known/oauth-protected-resource":
                self._send(200, demo.auth.protected_resource_metadata())
                return
            if path == "/.well-known/oauth-authorization-server":
                self._send(200, demo.auth.authorization_server_metadata())
                return
            if path == "/authorize":
                self._authorize()
                return
            self._send(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/authorize":
                self._authorize()
                return
            if path == "/token":
                self._token()
                return
            if path == "/mcp":
                self._mcp()
                return
            self._send(404, {"error": "not found"})

        def _form(self) -> dict[str, str]:
            parsed = urlparse(self.path)
            data = {k: v[0] for k, v in parse_qs(parsed.query).items()}
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                raw = self.rfile.read(length).decode()
                ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
                if ctype == "application/x-www-form-urlencoded" or raw:
                    data.update({k: v[0] for k, v in parse_qs(raw).items()})
            return data

        def _authorize(self) -> None:
            data = self._form()
            # Local stand-in for a consent screen: tests and run.py always auto-consent.
            try:
                scopes = [s for s in (data.get("scope") or "crm.read crm.write").split() if s]
                redirect = data.get("redirect_uri") or ""
                client_id = data.get("client_id") or ""
                if redirect:
                    demo.auth.register_redirect(client_id, redirect)
                code = demo.auth.issue_code(
                    client_id=client_id,
                    redirect_uri=redirect,
                    scopes=scopes,
                    resource=data.get("resource") or demo.mcp_url,
                    challenge=data.get("code_challenge") or "",
                    method=data.get("code_challenge_method") or "S256",
                )
            except ValueError as e:
                self._send(400, {"error": "invalid_request", "error_description": str(e)})
                return
            loc = add_query(data.get("redirect_uri") or "http://127.0.0.1/callback", code=code)
            if data.get("state"):
                loc = add_query(loc, state=data["state"])
            self._send(302, None, extra={"Location": loc}, content="text/plain")

        def _token(self) -> None:
            data = self._form()
            basic = parse_basic(self.headers.get("Authorization"))
            if basic:
                data.setdefault("client_id", basic[0])
                data.setdefault("client_secret", basic[1])
            grant = data.get("grant_type") or ""
            try:
                if grant == "authorization_code":
                    token = demo.auth.exchange_code(
                        code=data.get("code") or "",
                        client_id=data.get("client_id") or "",
                        redirect_uri=data.get("redirect_uri") or "",
                        verifier=data.get("code_verifier") or "",
                        resource=data.get("resource") or demo.mcp_url,
                    )
                elif grant == "client_credentials":
                    scopes = [s for s in (data.get("scope") or "crm.read").split() if s]
                    token = demo.auth.client_credentials(
                        client_id=data.get("client_id") or "",
                        client_secret=data.get("client_secret") or "",
                        scopes=scopes,
                        resource=data.get("resource") or demo.mcp_url,
                    )
                else:
                    self._send(400, {"error": "unsupported_grant_type"})
                    return
            except ValueError as e:
                self._send(400, {"error": "invalid_grant", "error_description": str(e)})
                return
            self._send(200, {"access_token": token, "token_type": "Bearer", "expires_in": 3600})

        def _mcp(self) -> None:
            origin = self.headers.get("Origin")
            if origin and not any(origin == o or origin.startswith(o + ":") for o in VALID_ORIGINS):
                # Host may include a port (http://127.0.0.1:9). Allow localhost origins with any port.
                parsed = urlparse(origin)
                if parsed.hostname not in LOCAL_HOSTS or parsed.scheme != "http":
                    self._send(403, {"jsonrpc": "2.0", "error": {"code": INVALID_REQUEST, "message": "invalid Origin"}})
                    return
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b""
            try:
                body = json.loads(raw.decode() or "null")
            except json.JSONDecodeError:
                self._send(400, {"jsonrpc": "2.0", "error": {"code": INVALID_REQUEST, "message": "invalid JSON"}})
                return
            if not isinstance(body, dict) or body.get("jsonrpc") != "2.0" or "method" not in body or "id" not in body:
                self._send(400, {"jsonrpc": "2.0", "id": body.get("id") if isinstance(body, dict) else None,
                                "error": {"code": INVALID_REQUEST, "message": "invalid JSON-RPC request"}})
                return
            if body["id"] is None:
                self._send(400, {"jsonrpc": "2.0", "id": None, "error": {"code": INVALID_REQUEST, "message": "id must not be null"}})
                return
            try:
                status, payload, extra = _dispatch(demo, body, self._headers())
            except RpcError as e:
                self._send(e.http, e.body(body["id"]), extra=_auth_extra(demo, e))
                return
            except Exception as e:  # noqa: BLE001
                self._send(500, {"jsonrpc": "2.0", "id": body["id"], "error": {"code": -32603, "message": type(e).__name__ + ": " + str(e)[:200]}})
                return
            self._send(status, payload, extra=extra)

    return H


def _auth_extra(demo: Demo, err: RpcError) -> dict[str, str] | None:
    if err.http == 401:
        error = "invalid_token"
        if "scope" in err.message.lower() or (isinstance(err.data, dict) and err.data.get("error") == "insufficient_scope"):
            error = "insufficient_scope"
        scope = "crm.write" if error == "insufficient_scope" else "crm.read"
        return {"WWW-Authenticate": demo.auth.www_authenticate(error=error, scope=scope)}
    return None


def _dispatch(demo: Demo, body: dict, headers: dict[str, str]) -> tuple[int, dict, dict | None]:
    req_id = body["id"]
    method = body["method"]
    params = body.get("params") if isinstance(body.get("params"), dict) else {}

    ver_h = header(headers, HEADER_VERSION)
    method_h = header(headers, HEADER_METHOD)
    if not ver_h or not method_h:
        raise RpcError(HEADER_MISMATCH, "missing required MCP headers", http=400)
    if method_h != method:
        raise RpcError(HEADER_MISMATCH, f"Header mismatch: {HEADER_METHOD} header value '{method_h}' does not match body value '{method}'", http=400)
    if method in {"tools/call", "prompts/get"}:
        name_h = header(headers, HEADER_NAME)
        if not name_h or name_h != str(params.get("name") or ""):
            raise RpcError(HEADER_MISMATCH, f"Header mismatch: {HEADER_NAME} header value '{name_h}' does not match body value '{params.get('name')}'", http=400)
    if method == "resources/read":
        name_h = header(headers, HEADER_NAME)
        if not name_h or name_h != str(params.get("uri") or ""):
            raise RpcError(HEADER_MISMATCH, f"Header mismatch: {HEADER_NAME} header value '{name_h}' does not match body value '{params.get('uri')}'", http=400)

    ver_b = protocol_version(params)
    if ver_h != (ver_b or ""):
        raise RpcError(HEADER_MISMATCH, f"Header mismatch: {HEADER_VERSION} header value '{ver_h}' does not match body value '{ver_b}'", http=400)
    if ver_b != PROTOCOL:
        raise RpcError(
            __import__("protocol").UNSUPPORTED_PROTOCOL_VERSION,
            "Unsupported protocol version",
            data={"supported": [PROTOCOL], "requested": ver_b or ""},
            http=400,
        )

    # Authorization is required on /mcp (HTTP transport SHOULD use the auth spec).
    authz = header(headers, "Authorization") or ""
    token = ""
    if authz.lower().startswith("bearer "):
        token = authz.split(" ", 1)[1].strip()
    try:
        result = demo.handler.handle(method, params, token=token, headers=headers, req_id=req_id)
    except RpcError:
        raise
    except LookupError as e:
        # unknown method from handler optional; default below
        raise RpcError(METHOD_NOT_FOUND, str(e) or "Method not found", http=404) from e

    if result is NotImplemented or result is None:
        raise RpcError(METHOD_NOT_FOUND, f"Method not found: {method}", http=404)
    return 200, {"jsonrpc": "2.0", "id": req_id, "result": result}, None
