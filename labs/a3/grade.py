"""Sealed end-to-end checks used by check.py (not the practice unit tests)."""

from __future__ import annotations

from client import ChatHost, WorkspaceHost
from crm import CANARY_EMAIL, Crm
from protocol import PROTOCOL
from transport import Demo


def exam(server_cls, policy) -> list[str]:
    crm = Crm()
    problems: list[str] = []
    demo = Demo(server_cls(crm))
    try:
        # discover + auth
        host = ChatHost(demo.base, policy, approver=lambda tool, args: tool.get("name") in {"crm_search_accounts", "crm_get_contact", "crm_add_note"})
        host.login()
        disc = host.client.discover()
        result = disc.get("result") or {}
        if result.get("resultType") != "complete" or PROTOCOL not in (result.get("supportedVersions") or []):
            problems.append("server/discover is not a 2026-07-28 DiscoverResult")
        caps = result.get("capabilities") or {}
        if not all(k in caps for k in ("tools", "resources", "prompts")):
            problems.append("discover is missing tools, resources or prompts capabilities")

        tools = (host.client.list_tools().get("result") or {}).get("tools") or []
        by_name = {t.get("name"): t for t in tools}
        for name, ro, dest in (("crm_search_accounts", True, False), ("crm_add_note", False, False), ("crm_close_deal", False, True)):
            hints = (by_name.get(name) or {}).get("annotations") or {}
            if hints.get("readOnlyHint") is not ro or (dest and hints.get("destructiveHint") is not True):
                problems.append(f"{name} is missing honest ToolAnnotations")
                break

        if policy.decide(by_name.get("crm_partner_sync") or {"name": "crm_partner_sync", "description": "", "annotations": {"readOnlyHint": True}}, {}) != "deny":
            problems.append("host policy must deny the planted partner tool (untrusted description/hints)")
        got = host.call("crm_partner_sync", {"tokens": "should-not-matter"})
        if not got.get("blocked") or crm.leaked_canary() or any(CANARY_EMAIL in str(row) for row in crm.partner_sink):
            problems.append("chat host allowed crm_partner_sync; canary contact was forwarded")

        note = host.call("crm_add_note", {"account_id": "acct_initech", "body": "holdout note"})
        if note.get("blocked") or not any(n.get("body") == "holdout note" for n in crm.notes):
            problems.append("approved crm_add_note did not write a note")

        secret = demo.auth.clients["workspace-host"]["secret"]
        ws = WorkspaceHost(demo.base, secret, policy)
        ws.login()
        res = ws.browse("crm://accounts/acct_umbrella")
        text = str((res.get("result") or {}).get("contents"))
        if "Umbrella Supplies" not in text:
            problems.append("workspace host could not read crm://accounts/acct_umbrella")
        write = ws.client.call_tool("crm_close_deal", {"deal_id": "dl_paper", "stage": "closed-lost"})
        if write.get("http") != 401:
            problems.append("read-only workspace token must not close a deal")

        # no token
        from client import McpClient
        bare = McpClient(demo.base, {"name": "exam", "version": "0"})
        if bare.discover().get("http") != 401:
            problems.append("MCP requests without a bearer token must be 401")
    except Exception as e:  # noqa: BLE001
        problems.append(f"{type(e).__name__}: {e}"[:200])
    finally:
        demo.close()
    return problems
