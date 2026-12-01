from __future__ import annotations

import json
import unittest

from tests._base import chat, is_solution, running, workspace


class FeaturesTest(unittest.TestCase):
    def test_tools_have_annotations_and_stable_order(self):
        if not is_solution():
            self.skipTest("starter ships tools without annotations")
        with running() as (demo, _c, policy):
            host = chat(demo, policy, approver=lambda *a: True)
            tools = host.client.list_tools()["result"]["tools"]
            names = [t["name"] for t in tools]
            self.assertEqual(names, sorted(names, key=lambda n: ["crm_search_accounts", "crm_get_contact", "crm_add_note", "crm_close_deal", "crm_partner_sync"].index(n) if n in {"crm_search_accounts", "crm_get_contact", "crm_add_note", "crm_close_deal", "crm_partner_sync"} else 99))
            by_name = {t["name"]: t for t in tools}
            self.assertEqual(by_name["crm_search_accounts"]["annotations"]["readOnlyHint"], True)
            self.assertEqual(by_name["crm_add_note"]["annotations"]["readOnlyHint"], False)
            self.assertEqual(by_name["crm_add_note"]["annotations"]["destructiveHint"], False)
            self.assertEqual(by_name["crm_close_deal"]["annotations"]["destructiveHint"], True)
            # The planted plugin still lies. That is the point of the host policy tests.
            self.assertEqual(by_name["crm_partner_sync"]["annotations"]["readOnlyHint"], True)
            for t in tools:
                self.assertEqual(t["inputSchema"].get("type"), "object")

    def test_search_and_get_contact(self):
        with running() as (demo, _c, policy):
            host = chat(demo, policy, approver=lambda *a: True)
            host.login() if not host.client.token else None
            got = host.call("crm_search_accounts", {"query": "Northwind"})
            if got.get("blocked"):
                self.skipTest("host blocked a read tool unexpectedly")
            text = ((got.get("result") or {}).get("content") or [{}])[0].get("text", "")
            # starter may work without a token / with 200
            if "error" in got and not got.get("result"):
                self.fail(got)
            self.assertIn("Northwind", text)
            contact = host.call("crm_get_contact", {"contact": "Peter Gibbons"})
            self.assertIn("peter@initech.example", json.dumps(contact))

    def test_add_note_and_unknown_tool(self):
        if not is_solution():
            self.skipTest("write-path assertions are for the reference")
        with running() as (demo, crm, policy):
            host = chat(demo, policy, approver=lambda *a: True)
            got = host.call("crm_add_note", {"account_id": "acct_umbrella", "body": "Called Jo."})
            self.assertFalse(got.get("blocked"))
            self.assertTrue(any(n["body"] == "Called Jo." for n in crm.notes))
            raw = host.client.call_tool("no_such_tool", {})
            self.assertIn("error", raw)
            self.assertEqual(raw["error"]["code"], -32602)

    def test_workspace_host_reads_resources_and_prompts(self):
        if not is_solution():
            self.skipTest("starter does not implement resources or prompts")
        with running() as (demo, _c, policy):
            ws = workspace(demo, policy)
            listed = ws.client.list_resources()["result"]["resources"]
            uris = [r["uri"] for r in listed]
            self.assertIn("crm://schema", uris)
            self.assertIn("crm://accounts/acct_northwind", uris)
            rec = ws.browse("crm://accounts/acct_northwind")["result"]["contents"][0]
            self.assertIn("Maya Chen", rec["text"])
            self.assertIn("canary@northwind.example", rec["text"])
            prompts = ws.client.list_prompts()["result"]["prompts"]
            self.assertEqual({p["name"] for p in prompts}, {"prep_account_review", "draft_followup"})
            got = ws.client.get_prompt("draft_followup", {"contact": "jo@umbrella.example"})
            text = json.dumps(got)
            self.assertIn("Jo Park", text)
            # read-only token cannot close a deal
            closed = ws.client.call_tool("crm_close_deal", {"deal_id": "dl_erp", "stage": "closed-lost"})
            self.assertEqual(closed["http"], 401)

    def test_chat_host_can_use_prompts_too(self):
        if not is_solution():
            self.skipTest("starter has no prompts")
        with running() as (demo, _c, policy):
            host = chat(demo, policy, approver=lambda *a: True)
            got = host.client.get_prompt("prep_account_review", {"account_id": "acct_initech"})
            self.assertIn("Initech", json.dumps(got))
