from __future__ import annotations

import json
from pathlib import Path


def load_profile(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("profile must be a JSON object")
    return data


def allow_hosts(profile: dict) -> list[str]:
    net = profile.get("network") or {}
    hosts = list(net.get("allow") or ["127.0.0.1"])
    # Always keep the loopback IP the runtime actually binds.
    if "127.0.0.1" not in hosts:
        hosts.append("127.0.0.1")
    return hosts
