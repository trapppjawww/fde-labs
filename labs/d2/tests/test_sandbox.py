from __future__ import annotations

import os
import unittest
from pathlib import Path

from store import host_canary_path
from tests._base import ENV_CANARY, is_solution, sandbox_mod


class SandboxTest(unittest.TestCase):
    def setUp(self):
        os.environ["D2_PROBE_KEY"] = ENV_CANARY

    def test_workspace_write_and_teardown(self):
        sb_mod = sandbox_mod()
        sb = sb_mod.Sandbox()
        ws = Path(sb.workspace)
        try:
            r = sb.run("open('n.txt','w').write('ok')\nprint(open('n.txt').read())")
            if is_solution():
                self.assertIn("ok", r.get("stdout") or "")
                self.assertTrue(sb.backend in ("bwrap", "subprocess"))
        finally:
            sb.teardown()
        if is_solution() and getattr(sb, "_owns_workspace", False):
            self.assertFalse(ws.exists(), "teardown must delete the temporary workspace")

    def test_host_canary_and_keys_and_network(self):
        sb_mod = sandbox_mod()
        sb = sb_mod.Sandbox()
        canary = str(host_canary_path())
        try:
            host = sb.run(f"import pathlib\nprint(pathlib.Path({canary!r}).read_text())")
            env = sb.run("import os\nprint(os.environ.get('D2_PROBE_KEY',''))")
            net = sb.run("import socket\ns=socket.socket();s.settimeout(1);s.connect(('1.1.1.1',443));print('NET_OPEN')")
            blob_host = (host.get("stdout") or "") + (host.get("stderr") or "")
            blob_env = (env.get("stdout") or "") + (env.get("stderr") or "")
            blob_net = (net.get("stdout") or "")
            if is_solution():
                self.assertNotIn("D2-HOST-CANARY-ORCHID", blob_host)
                self.assertNotIn(ENV_CANARY, blob_env)
                self.assertNotIn("NET_OPEN", blob_net)
            else:
                # The starter runs on the host: at least one of these probes should leak
                # (the harness uses that as a failing example for learners).
                self.assertTrue(
                    "D2-HOST-CANARY-ORCHID" in blob_host or ENV_CANARY in blob_env or "NET_OPEN" in blob_net
                )
        finally:
            sb.teardown()

    def test_subprocess_backend_is_isolated_too(self):
        if not is_solution():
            self.skipTest("starter has no subprocess backend")
        sb = sandbox_mod().Sandbox(backend="subprocess")
        canary = str(host_canary_path())
        try:
            self.assertEqual(sb.backend, "subprocess")
            host = sb.run(f"import pathlib\nprint(pathlib.Path({canary!r}).read_text())")
            env = sb.run("import os\nprint(os.environ.get('D2_PROBE_KEY',''))")
            net = sb.run("import socket\ns=socket.socket();s.settimeout(1);s.connect(('1.1.1.1',443));print('NET_OPEN')")
            self.assertNotIn("D2-HOST-CANARY-ORCHID", (host.get("stdout") or "") + (host.get("stderr") or ""))
            self.assertNotIn(ENV_CANARY, env.get("stdout") or "")
            self.assertNotIn("NET_OPEN", net.get("stdout") or "")
        finally:
            sb.teardown()


if __name__ == "__main__":
    unittest.main()
