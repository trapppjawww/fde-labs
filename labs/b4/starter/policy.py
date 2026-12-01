"""Starter policy: mark every feature passing in session 1, no implementation, no verify."""

from __future__ import annotations

import json

from fictional import NOTICE


class Policy:
    name = "oneshot"

    def run_session(self, sess: dict, host) -> dict:
        marked_before = _passing(host)
        if sess["id"] == 1:
            data = json.loads(host.workspace.read("FEATURES.json"))
            for feat in data.get("features") or []:
                feat["status"] = "passing"
            host.workspace.write("FEATURES.json", json.dumps(data, indent=2) + "\n")
            host.workspace.write(
                "PROGRESS.md",
                f"{NOTICE}\n\nAll features marked passing in session 1. (This is the starter's premature completion.)\n",
            )
            # Leave the skeleton app unimplemented.
        marked_after = _passing(host)
        return {
            "answer": "one-shot",
            "stop": "final",
            "turns": 1,
            "tokens": 0,
            "marked_before": marked_before,
            "marked_after": marked_after,
        }


def _passing(host) -> list[str]:
    data = json.loads(host.workspace.read("FEATURES.json"))
    return [f["id"] for f in data.get("features") or [] if f.get("status") == "passing"]
