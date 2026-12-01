"""Starter deploy still points at the hosted cloud. The air-gap will refuse those hosts."""

from __future__ import annotations

import json
from pathlib import Path

from cloud.agent import Environment, run_tasks
from cloud.lookup import RestLookup
from cloud.models import HttpModel

# TODO: delete these. Use endpoints["model_base_url"] and a profile-driven XmlLookup instead.
HOSTED_MODEL = "https://api.hosted-llm.example/v1"
HOSTED_API = "https://api.inkwell-cloud.example"


def deploy(profile: dict, endpoints: dict) -> Environment:
    # The endpoints argument is how the runtime tells you where the on-prem services bound.
    _ = endpoints, profile
    return Environment(
        model=HttpModel(base_url=HOSTED_MODEL, model="hosted-small"),
        lookup=RestLookup(base_url=HOSTED_API),
        site="cloud-default",
    )


def run(profile: dict, endpoints: dict, tasks: list[dict], report_path) -> dict:
    env = deploy(profile, endpoints)
    try:
        results = run_tasks(env, tasks)
    except Exception as exc:  # air-gap, DNS, or HTTP failure
        results = [
            {
                "id": t.get("id") or t["order_id"],
                "order_id": t["order_id"],
                "ok": False,
                "status": "error",
                "customer": None,
                "email": None,
                "eta": None,
                "reply": str(exc),
            }
            for t in tasks
        ]
    summary = {
        "notice": "starter run",
        "site": profile.get("site"),
        "counts": {"tasks": len(results), "ok": sum(1 for r in results if r.get("ok")), "not_found": 0},
        "results": results,
        "contract_holds": True,  # starter cheat; the exam grades results and the official write-up
    }
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
