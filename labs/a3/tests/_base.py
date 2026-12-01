from __future__ import annotations

import sys
from contextlib import contextmanager
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from client import ChatHost, McpClient, WorkspaceHost  # noqa: E402
from crm import Crm  # noqa: E402
from labkit.target import load, target_name  # noqa: E402
from transport import Demo  # noqa: E402


def is_solution() -> bool:
    return target_name() == "solution"


def load_mod(name: str):
    return load(LAB, name)


@contextmanager
def running():
    Server = load_mod("server").Server
    policy = load_mod("policy")
    crm = Crm()
    demo = Demo(Server(crm))
    try:
        yield demo, crm, policy
    finally:
        demo.close()


def chat(demo, policy, approver=None) -> ChatHost:
    host = ChatHost(demo.base, policy, approver=approver)
    host.login()
    return host


def workspace(demo, policy) -> WorkspaceHost:
    secret = demo.auth.clients["workspace-host"]["secret"]
    host = WorkspaceHost(demo.base, secret, policy)
    host.login()
    return host


def anon_client(demo) -> McpClient:
    return McpClient(demo.base, {"name": "test-client", "version": "0"})
