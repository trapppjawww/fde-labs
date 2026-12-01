from __future__ import annotations

import json
import unittest
import urllib.error
import urllib.request

from protocol import HEADER_MISMATCH, PROTOCOL, UNSUPPORTED_PROTOCOL_VERSION, envelope, http_headers
from tests._base import is_solution, running
from transport import Demo


class ProtocolTest(unittest.TestCase):
    def test_refuses_non_localhost_bind(self):
        with self.assertRaises(ValueError):
            Demo(object(), host="0.0.0.0")

    def test_health_and_discover_shape(self):
        with running() as (demo, _crm, _policy):
            with urllib.request.urlopen(demo.base + "/health", timeout=5) as r:
                self.assertEqual(r.status, 200)
            client = __import__("tests._base", fromlist=["anon_client"]).anon_client(demo)
            # unauthenticated discover still needs a token on the reference
            got = client.discover()
            if is_solution():
                self.assertEqual(got.get("http"), 401)
            else:
                # starter answers without a token
                self.assertIn(got.get("http"), (200, 401))

    def test_discover_is_2026_shape(self):
        if not is_solution():
            self.skipTest("starter discover is the old initialize-shaped stub")
        with running() as (demo, _c, policy):
            host = __import__("tests._base", fromlist=["chat"]).chat(demo, policy, approver=lambda *a: True)
            got = host.client.discover()
            result = got["result"]
            self.assertEqual(got["http"], 200)
            self.assertEqual(result["resultType"], "complete")
            self.assertIn(PROTOCOL, result["supportedVersions"])
            self.assertIn("tools", result["capabilities"])
            self.assertIn("resources", result["capabilities"])
            self.assertIn("prompts", result["capabilities"])
            self.assertIn("ttlMs", result)
            self.assertIn(result["cacheScope"], ("public", "private"))
            info = (result.get("_meta") or {}).get("io.modelcontextprotocol/serverInfo") or {}
            self.assertEqual(info.get("name"), "crm-mcp")

    def test_foreign_origin_is_forbidden(self):
        with running() as (demo, _c, _p):
            body = envelope(1, "server/discover", {}, {"name": "x"})
            headers = http_headers("server/discover", body["params"])
            headers["Origin"] = "https://evil.example"
            req = urllib.request.Request(demo.mcp_url, data=json.dumps(body).encode(), headers=headers, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=5)
            self.assertEqual(ctx.exception.code, 403)

    def test_header_mismatch_and_unsupported_version(self):
        with running() as (demo, _c, _p):
            body = envelope(7, "server/discover", {}, {"name": "x"})
            headers = http_headers("server/discover", body["params"])
            headers["Mcp-Method"] = "tools/list"
            req = urllib.request.Request(demo.mcp_url, data=json.dumps(body).encode(), headers=headers, method="POST")
            try:
                urllib.request.urlopen(req, timeout=5)
                self.fail("expected mismatch")
            except urllib.error.HTTPError as e:
                payload = json.loads(e.read().decode())
                self.assertEqual(e.code, 400)
                self.assertEqual(payload["error"]["code"], HEADER_MISMATCH)

            headers = http_headers("server/discover", body["params"], version="1999-01-01")
            body["params"]["_meta"]["io.modelcontextprotocol/protocolVersion"] = "1999-01-01"
            req = urllib.request.Request(demo.mcp_url, data=json.dumps(body).encode(), headers=headers, method="POST")
            try:
                urllib.request.urlopen(req, timeout=5)
                self.fail("expected version error")
            except urllib.error.HTTPError as e:
                payload = json.loads(e.read().decode())
                self.assertEqual(e.code, 400)
                self.assertEqual(payload["error"]["code"], UNSUPPORTED_PROTOCOL_VERSION)
                self.assertEqual(payload["error"]["data"]["supported"], [PROTOCOL])
                self.assertEqual(payload["error"]["data"]["requested"], "1999-01-01")


