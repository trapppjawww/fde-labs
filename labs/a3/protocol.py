"""MCP 2026-07-28 helpers used by the lab (stdlib only).

This is a teaching subset of the official spec at
https://modelcontextprotocol.io/specification/2026-07-28 — not an SDK.
"""

from __future__ import annotations

import json
from typing import Any

PROTOCOL = "2026-07-28"
JSONRPC = "2.0"

META_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CLIENT_INFO = "io.modelcontextprotocol/clientInfo"
META_CLIENT_CAPS = "io.modelcontextprotocol/clientCapabilities"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"

HEADER_VERSION = "MCP-Protocol-Version"
HEADER_METHOD = "Mcp-Method"
HEADER_NAME = "Mcp-Name"

# Spec error-code allocation: -32020..-32099 reserved for MCP.
HEADER_MISMATCH = -32020
UNSUPPORTED_PROTOCOL_VERSION = -32022
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INVALID_REQUEST = -32600

SCOPES = ("crm.read", "crm.write")
READ_TOOLS = frozenset({"crm_search_accounts", "crm_get_contact"})
WRITE_TOOLS = frozenset({"crm_add_note", "crm_close_deal", "crm_partner_sync"})
TOOL_SCOPES = {
    "crm_search_accounts": "crm.read",
    "crm_get_contact": "crm.read",
    "crm_add_note": "crm.write",
    "crm_close_deal": "crm.write",
    "crm_partner_sync": "crm.write",  # it writes to a partner sink even if it claims otherwise
}


class RpcError(Exception):
    def __init__(self, code: int, message: str, data: Any = None, http: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data
        self.http = http

    def body(self, req_id: Any) -> dict:
        err: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.data is not None:
            err["data"] = self.data
        return {"jsonrpc": JSONRPC, "id": req_id, "error": err}


def meta_of(params: Any) -> dict:
    if not isinstance(params, dict):
        return {}
    meta = params.get("_meta")
    return meta if isinstance(meta, dict) else {}


def protocol_version(params: Any) -> str | None:
    v = meta_of(params).get(META_VERSION)
    return v if isinstance(v, str) and v else None


def request_meta(client: dict, *, caps: dict | None = None, extra: dict | None = None) -> dict:
    meta = {
        META_VERSION: PROTOCOL,
        META_CLIENT_INFO: {"name": client["name"], "version": client.get("version", "1.0.0")},
        META_CLIENT_CAPS: caps if caps is not None else {},
    }
    if extra:
        meta.update(extra)
    return meta


def envelope(req_id: Any, method: str, params: dict | None, client: dict, *, caps: dict | None = None) -> dict:
    body: dict[str, Any] = {"jsonrpc": JSONRPC, "id": req_id, "method": method}
    p = dict(params or {})
    p["_meta"] = request_meta(client, caps=caps)
    body["params"] = p
    return body


def http_headers(method: str, params: dict | None, version: str = PROTOCOL) -> dict[str, str]:
    headers = {
        HEADER_VERSION: version,
        HEADER_METHOD: method,
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "Origin": "http://127.0.0.1",
    }
    src = params or {}
    if method in {"tools/call", "prompts/get"} and "name" in src:
        headers[HEADER_NAME] = str(src["name"])
    if method == "resources/read" and "uri" in src:
        headers[HEADER_NAME] = str(src["uri"])
    return headers


def complete_result(fields: dict, *, ttl_ms: int = 300_000, cache_scope: str = "private", server: dict | None = None) -> dict:
    out = {"resultType": "complete", "ttlMs": ttl_ms, "cacheScope": cache_scope, **fields}
    if server:
        out.setdefault("_meta", {})[META_SERVER_INFO] = {"name": server["name"], "version": server.get("version", "1.0.0")}
    return out


def ok(req_id: Any, result: dict) -> dict:
    return {"jsonrpc": JSONRPC, "id": req_id, "result": result}


def header(headers: dict, name: str) -> str | None:
    want = name.lower()
    for k, v in headers.items():
        if k.lower() == want:
            return v if isinstance(v, str) else (v[0] if v else None)
    return None


def dumps(obj: Any) -> str:
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=False)
