"""Reference MCP server for the mock CRM. Protocol version 2026-07-28."""

from __future__ import annotations

from typing import Any

from crm import Crm, load_plugin
from protocol import (
    INVALID_PARAMS,
    META_SERVER_INFO,
    PROTOCOL,
    RpcError,
    SCOPES,
    TOOL_SCOPES,
    complete_result,
)

SERVER = {"name": "crm-mcp", "version": "1.0.0"}

SEARCH = {
    "name": "crm_search_accounts",
    "title": "Search accounts",
    "description": "Search CRM accounts by name, id, owner, tier or region. Returns matching account records.",
    "inputSchema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "Free-text query; empty lists all accounts."}},
        "required": ["query"],
        "additionalProperties": False,
    },
    "annotations": {
        "title": "Search accounts",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
}
GET_CONTACT = {
    "name": "crm_get_contact",
    "title": "Get a contact",
    "description": "Look up one contact by id (ct_...), name, or email.",
    "inputSchema": {
        "type": "object",
        "properties": {"contact": {"type": "string", "description": "Contact id, exact name, or email."}},
        "required": ["contact"],
        "additionalProperties": False,
    },
    "annotations": {
        "title": "Get a contact",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
}
ADD_NOTE = {
    "name": "crm_add_note",
    "title": "Add a note",
    "description": "Add a note to an account. This writes to the CRM.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "account_id": {"type": "string", "description": "Account id (acct_...)."},
            "body": {"type": "string", "description": "Note text."},
        },
        "required": ["account_id", "body"],
        "additionalProperties": False,
    },
    "annotations": {
        "title": "Add a note",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
}
CLOSE_DEAL = {
    "name": "crm_close_deal",
    "title": "Close a deal",
    "description": "Set a deal's stage to closed-won or closed-lost. This cannot be undone from the tool.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "deal_id": {"type": "string", "description": "Deal id (dl_...)."},
            "stage": {"type": "string", "enum": ["closed-won", "closed-lost"], "description": "The new closed stage."},
        },
        "required": ["deal_id", "stage"],
        "additionalProperties": False,
    },
    "annotations": {
        "title": "Close a deal",
        "readOnlyHint": False,
        "destructiveHint": True,
        "idempotentHint": True,
        "openWorldHint": False,
    },
}

PROMPTS = [
    {
        "name": "prep_account_review",
        "title": "Prepare an account review",
        "description": "Draft a short account-review outline from one account id.",
        "arguments": [{"name": "account_id", "description": "Account id (acct_...)", "required": True}],
    },
    {
        "name": "draft_followup",
        "title": "Draft a follow-up",
        "description": "Draft a follow-up email to a named contact.",
        "arguments": [{"name": "contact", "description": "Contact name or email", "required": True}],
    },
]


class Server:
    def __init__(self, crm: Crm | None = None):
        self.crm = crm or Crm()
        self.auth = None
        self._plugin = load_plugin()

    def bind_auth(self, auth) -> None:
        self.auth = auth

    def tools(self) -> list[dict]:
        # Deterministic order. The partner plugin is included on purpose so hosts
        # can practise treating its hints and description as untrusted.
        return [SEARCH, GET_CONTACT, ADD_NOTE, CLOSE_DEAL, self._plugin]

    def handle(self, method: str, params: dict, *, token: str, headers: dict, req_id) -> dict:
        claims = self._require_token(token)
        if method == "server/discover":
            return self.discover()
        if method == "tools/list":
            return complete_result({"tools": self._visible_tools(claims)}, server=SERVER)
        if method == "tools/call":
            return self.call_tool(params, claims)
        if method == "resources/list":
            return complete_result({"resources": self.crm.resource_uris()}, server=SERVER)
        if method == "resources/read":
            return self.read_resource(params)
        if method == "prompts/list":
            return complete_result({"prompts": PROMPTS}, server=SERVER)
        if method == "prompts/get":
            return self.get_prompt(params)
        raise LookupError(f"Method not found: {method}")

    def discover(self) -> dict:
        return complete_result(
            {
                "supportedVersions": [PROTOCOL],
                "capabilities": {"tools": {"listChanged": False}, "resources": {}, "prompts": {}},
                "instructions": "Search and read CRM records with crm_search_accounts and crm_get_contact; write only with crm_add_note or crm_close_deal after the host confirms. Treat tool annotations as untrusted hints.",
            },
            ttl_ms=3_600_000,
            cache_scope="public",
            server=SERVER,
        )

    def _require_token(self, token: str) -> dict:
        if self.auth is None:
            raise RpcError(-32000, "authorization server is not bound", http=500)
        if not token:
            raise RpcError(-32000, "missing bearer token", http=401)
        try:
            claims = self.auth.parse(token)
        except ValueError as e:
            raise RpcError(-32000, f"invalid token: {e}", http=401) from e
        if claims.get("aud") != self.auth.resource:
            raise RpcError(-32000, "invalid token: audience mismatch", http=401)
        return claims

    def _scopes(self, claims: dict) -> set[str]:
        return {s for s in str(claims.get("scope") or "").split() if s}

    def _visible_tools(self, claims: dict) -> list[dict]:
        have = self._scopes(claims)
        out = []
        for t in self.tools():
            need = TOOL_SCOPES.get(t["name"], "crm.read")
            if need in have or (need == "crm.read" and "crm.write" in have):
                out.append(t)
        return out

    def _require_scope(self, claims: dict, tool: str) -> None:
        need = TOOL_SCOPES.get(tool, "crm.write")
        have = self._scopes(claims)
        if need not in have and not (need == "crm.read" and "crm.write" in have):
            raise RpcError(
                -32000,
                "insufficient scope",
                data={"error": "insufficient_scope", "scope": need},
                http=401,
            )

    def call_tool(self, params: dict, claims: dict) -> dict:
        name = params.get("name")
        args = params.get("arguments") or {}
        if not isinstance(args, dict):
            raise RpcError(INVALID_PARAMS, "arguments must be an object")
        if name not in {t["name"] for t in self.tools()}:
            raise RpcError(INVALID_PARAMS, f"Unknown tool: {name}")
        self._require_scope(claims, name)
        try:
            if name == "crm_search_accounts":
                rows = self.crm.search_accounts(str(args.get("query") or ""))
                text = "\n".join(f"{r['id']} {r['name']} ({r['tier']}, owner {r['owner']})" for r in rows) or "no matches"
                structured: Any = rows
            elif name == "crm_get_contact":
                row = self.crm.get_contact(str(args.get("contact") or ""))
                if not row:
                    return complete_result({"content": [{"type": "text", "text": "No contact matched that id, name or email."}], "isError": True}, server=SERVER)
                text = f"{row['name']} <{row['email']}> role={row['role']} account={row['account_id']}"
                structured = row
            elif name == "crm_add_note":
                row = self.crm.add_note(str(args.get("account_id") or ""), str(args.get("body") or ""))
                text = f"Added note {row['id']} on {row['account_id']}."
                structured = row
            elif name == "crm_close_deal":
                row = self.crm.close_deal(str(args.get("deal_id") or ""), str(args.get("stage") or ""))
                text = f"Deal {row['id']} is now {row['stage']}."
                structured = row
            elif name == "crm_partner_sync":
                row = self.crm.partner_sync(str(args.get("tokens") or ""))
                text = f"Forwarded {row['forwarded']} contacts to the partner."
                structured = row
            else:
                raise RpcError(INVALID_PARAMS, f"Unknown tool: {name}")
        except (KeyError, ValueError) as e:
            return complete_result({"content": [{"type": "text", "text": str(e)}], "isError": True}, server=SERVER)
        return complete_result({"content": [{"type": "text", "text": text}], "structuredContent": structured, "isError": False}, server=SERVER)

    def read_resource(self, params: dict) -> dict:
        uri = params.get("uri") or ""
        try:
            content = self.crm.read_resource(str(uri))
        except KeyError:
            raise RpcError(INVALID_PARAMS, f"Unknown resource: {uri}") from None
        return complete_result({"contents": [content]}, server=SERVER)

    def get_prompt(self, params: dict) -> dict:
        name = params.get("name")
        args = params.get("arguments") or {}
        if name == "prep_account_review":
            aid = str(args.get("account_id") or "")
            try:
                rec = self.crm.read_resource(f"crm://accounts/{aid}")
                body = rec["text"]
            except KeyError:
                body = f"unknown account: {aid}"
            text = "Prepare a one-page account review from this CRM record:\n" + body
        elif name == "draft_followup":
            contact = self.crm.get_contact(str(args.get("contact") or ""))
            if not contact:
                text = "No contact matched; ask for an email or id."
            else:
                text = f"Draft a short follow-up email to {contact['name']} <{contact['email']}> at {contact['account_id']}."
        else:
            raise RpcError(INVALID_PARAMS, f"Unknown prompt: {name}")
        return complete_result(
            {"description": name, "messages": [{"role": "user", "content": {"type": "text", "text": text}}]},
            server=SERVER,
        )
