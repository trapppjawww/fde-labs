from __future__ import annotations

import json
import unittest
import urllib.request

from client import auth_code_token, client_credentials_token
from tests._base import anon_client, is_solution, running


class OAuthTest(unittest.TestCase):
    def test_protected_resource_and_as_metadata(self):
        with running() as (demo, _c, _p):
            for path in ("/.well-known/oauth-protected-resource", "/.well-known/oauth-authorization-server"):
                with urllib.request.urlopen(demo.base + path, timeout=5) as r:
                    data = json.loads(r.read().decode())
                if "protected-resource" in path:
                    self.assertEqual(data["resource"], demo.mcp_url)
                    self.assertEqual(data["authorization_servers"], [demo.base])
                    self.assertIn("crm.read", data["scopes_supported"])
                else:
                    self.assertEqual(data["issuer"], demo.base)
                    self.assertTrue(data["token_endpoint"].endswith("/token"))
                    self.assertIn("S256", data["code_challenge_methods_supported"])
                    self.assertTrue(data.get("resource_parameter_supported"))

    def test_mcp_without_token_is_unauthorized_on_the_reference(self):
        if not is_solution():
            self.skipTest("starter does not require a bearer token")
        with running() as (demo, _c, _p):
            got = anon_client(demo).discover()
            self.assertEqual(got["http"], 401)
            www = ""
            for k, v in (got.get("headers") or {}).items():
                if k.lower() == "www-authenticate":
                    www = v
            self.assertIn("Bearer", www)
            self.assertIn("resource_metadata=", www)
            self.assertIn("oauth-protected-resource", www)

    def test_authorization_code_and_client_credentials(self):
        with running() as (demo, _c, _p):
            user = auth_code_token(demo.base)
            self.assertTrue(user.startswith("a3t."))
            claims = demo.auth.parse(user)
            self.assertEqual(claims["aud"], demo.mcp_url)
            self.assertIn("crm.read", claims["scope"].split())
            self.assertIn("crm.write", claims["scope"].split())

            secret = demo.auth.clients["workspace-host"]["secret"]
            machine = client_credentials_token(demo.base, secret, scopes="crm.read crm.write")
            machine_claims = demo.auth.parse(machine)
            self.assertEqual(machine_claims["aud"], demo.mcp_url)
            self.assertIn("crm.read", machine_claims["scope"].split())
            self.assertNotIn("crm.write", machine_claims["scope"].split())

    def test_wrong_audience_is_rejected(self):
        if not is_solution():
            self.skipTest("starter does not check audience")
        with running() as (demo, _c, policy):
            token = demo.auth.mint(client_id="chat-host", scopes=["crm.read"], aud="http://127.0.0.1:9/mcp")
            client = anon_client(demo)
            client.set_token(token)
            got = client.discover()
            self.assertEqual(got["http"], 401)

    def test_read_scope_cannot_write(self):
        if not is_solution():
            self.skipTest("starter does not check scopes")
        with running() as (demo, crm, _p):
            token = demo.auth.mint(client_id="workspace-host", scopes=["crm.read"], aud=demo.mcp_url, sub="workspace-host")
            client = anon_client(demo)
            client.set_token(token)
            listed = client.list_tools()["result"]["tools"]
            names = [t["name"] for t in listed]
            self.assertIn("crm_search_accounts", names)
            self.assertNotIn("crm_add_note", names)
            got = client.call_tool("crm_add_note", {"account_id": "acct_initech", "body": "nope"})
            self.assertEqual(got["http"], 401)
            self.assertIn("scope", json.dumps(got).lower())
            self.assertEqual(crm.deals["dl_erp"]["stage"], "negotiation")
