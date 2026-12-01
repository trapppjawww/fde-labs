"""Wire the frozen agent to an on-prem model and a legacy ERP, using only the profile."""

from __future__ import annotations

from cloud.agent import Environment, run_tasks
from cloud.models import HttpModel

from .legacy import XmlLookup
from . import report as report_mod


# Starter mistakes we do not make: no hosted model URL, no per-site if oakmere/northshore forks.


def deploy(profile: dict, endpoints: dict) -> Environment:
    model_url = endpoints["model_base_url"]
    erp_url = endpoints["erp_base_url"]
    model = HttpModel(base_url=model_url, model=profile.get("model", {}).get("name") or "onprem-tiny")
    lookup = XmlLookup(base_url=erp_url, erp=profile["erp"])
    return Environment(model=model, lookup=lookup, site=str(profile.get("site") or ""))


def run(profile: dict, endpoints: dict, tasks: list[dict], report_path) -> dict:
    env = deploy(profile, endpoints)
    results = run_tasks(env, tasks)
    ok = sum(1 for r in results if r.get("ok"))
    missing = sum(1 for r in results if r.get("status") == "not_found")
    summary = {
        "notice": "FICTIONAL DATA. Invented for the E3 lab. No real personal data.",
        "site": profile.get("site"),
        "model": profile.get("model", {}).get("name"),
        "endpoints": {k: v for k, v in endpoints.items()},
        "counts": {"tasks": len(results), "ok": ok, "not_found": missing},
        "results": results,
        "tradeoffs": {
            "air_gap": "The plant allowlist is loopback only; hosted model and cloud API hosts are blocked.",
            "local_model": "The frozen agent calls the same OpenAI-compatible client, pointed at the on-prem stub.",
            "legacy_stack": "The ERP is a full XML export. A profile field map normalizes tags, dates and statuses.",
            "change_control": "cloud/, runtime/ and data/ stay frozen. The adapter lives beside the agent, not inside it.",
            "generalize": "Plant differences belong in the profile (field map, status map, date format, model name), not if site == ... branches.",
        },
    }
    report_mod.render(summary, report_path)
    return summary
