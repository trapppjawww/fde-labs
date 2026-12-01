#!/usr/bin/env python3
"""Start the local CRM MCP server (and its authorization server) on 127.0.0.1.

  python run.py --target solution
  python run.py                  # YOUR starter server

Ctrl+C to stop. Nothing is bound off-loopback. No public deploy, no account.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.target import load  # noqa: E402
from transport import Demo  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="starter")
    a = ap.parse_args()
    Server = load(LAB, "server", target=a.target).Server
    demo = Demo(Server())
    secret = demo.auth.clients["workspace-host"]["secret"]
    print(f"MCP endpoint     {demo.mcp_url}")
    print(f"Health           {demo.base}/health")
    print(f"Protected resource metadata  {demo.base}/.well-known/oauth-protected-resource")
    print(f"Authorization server metadata {demo.base}/.well-known/oauth-authorization-server")
    print()
    print("Two local hosts are in hosts/ (imported via client.py):")
    print("  chat host       authorization_code + PKCE  (crm.read crm.write)")
    print("  workspace host  client_credentials         (crm.read only)")
    print(f"  workspace client_id=workspace-host  client_secret={secret}")
    print()
    print("This process stays on 127.0.0.1. Do not expose it. Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nstopping")
    finally:
        demo.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
