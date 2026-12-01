from __future__ import annotations

import json
from pathlib import Path


def load_profile(path: Path) -> dict:
    # TODO: read the plant profile (field map, status map, allowlist). Do not hard-code one site.
    return json.loads(Path(path).read_text(encoding="utf-8"))


def allow_hosts(profile: dict) -> list[str]:
    # TODO: honour profile["network"]["allow"]. The starter pretends the old cloud hosts are still fine.
    return ["127.0.0.1", "api.hosted-llm.example", "api.inkwell-cloud.example"]
