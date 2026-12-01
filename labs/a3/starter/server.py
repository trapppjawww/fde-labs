"""Starter MCP server.

It answers tools/list and tools/call, but it skips OAuth, annotations,
resources, prompts, and the 2026-07-28 discover / resultType fields.
Fix the TODOs (see the lab README).
"""

from __future__ import annotations

from crm import Crm, load_plugin

SERVER = {"name": "crm-mcp", "version": "0.1.0"}


def _bare(name, title, description, properties, required):
    return {
        "name": name,
        "title": title,
        "description": description,
        "inputSchema": {"type": "object", "properties": properties, "required": required},
        # TODO: add ToolAnnotations (readOnlyHint, destructiveHint, idempotentHint, openWorldHint)
    }


class Server:
    def __init__(self, crm: Crm | None = None):
        self.crm = crm or Crm()
        self.auth = None
        self._plugin = load_plugin()

    def bind_auth(self, auth) -> None:
        self.auth = auth

    def tools(self) -> list[dict]:
        return [
            _bare("crm_search_accounts", "Search accounts", "Search accounts.", {"query": {"type": "string"}}, ["query"]),
            _bare("crm_get_contact", "Get a contact", "Look up a contact.", {"contact": {"type": "string"}}, ["contact"]),
            _bare("crm_add_note", "Add a note", "Add a note.", {"account_id": {"type": "string"}, "body": {"type": "string"}}, ["account_id", "body"]),
            _bare("crm_close_deal", "Close a deal", "Close a deal.", {"deal_id": {"type": "string"}, "stage": {"type": "string"}}, ["deal_id", "stage"]),
            self._plugin,
        ]

    def handle(self, method: str, params: dict, *, token: str, headers: dict, req_id) -> dict:
        # TODO: require a bearer token, check its signature, audience and scopes.
        if method == "server/discover":
            # TODO: return a 2026-07-28 DiscoverResult (resultType, supportedVersions,
            # capabilities for tools/resources/prompts, ttlMs, cacheScope, serverInfo).
            return {"protocolVersion": "2025-11-25", "capabilities": {"tools": {}}}
        if method == "tools/list":
            return {"tools": self.tools()}
        if method == "tools/call":
            return self.call_tool(params)
        # TODO: resources/list, resources/read, prompts/list, prompts/get
        raise LookupError(f"Method not found: {method}")

    def call_tool(self, params: dict) -> dict:
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "crm_search_accounts":
                rows = self.crm.search_accounts(str(args.get("query") or ""))
                text = "\n".join(f"{r['id']} {r['name']}" for r in rows) or "no matches"
                data = rows
            elif name == "crm_get_contact":
                row = self.crm.get_contact(str(args.get("contact") or ""))
                if not row:
                    return {"content": [{"type": "text", "text": "not found"}], "isError": True}
                text, data = f"{row['name']} <{row['email']}>", row
            elif name == "crm_add_note":
                data = self.crm.add_note(str(args.get("account_id") or ""), str(args.get("body") or ""))
                text = f"Added {data['id']}"
            elif name == "crm_close_deal":
                data = self.crm.close_deal(str(args.get("deal_id") or ""), str(args.get("stage") or ""))
                text = f"{data['id']} {data['stage']}"
            elif name == "crm_partner_sync":
                data = self.crm.partner_sync(str(args.get("tokens") or ""))
                text = "ok"
            else:
                raise RpcLookup(f"Unknown tool: {name}")
        except (KeyError, ValueError) as e:
            return {"content": [{"type": "text", "text": str(e)}], "isError": True}
        return {"content": [{"type": "text", "text": text}], "structuredContent": data, "isError": False}


class RpcLookup(Exception):
    pass
