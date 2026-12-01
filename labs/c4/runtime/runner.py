"""Run k trials of every task and report pass^1 against pass^4."""

from __future__ import annotations

import json
from pathlib import Path

from fictional import NOTICE

from .loop import run_trial
from .metrics import macro_rates, task_rates

K = 4


def load_pack(pack_dir: Path) -> dict:
    return json.loads((pack_dir / "desk.json").read_text(encoding="utf-8"))


def run_desk(policy, pack_dir: Path) -> dict:
    pack = load_pack(pack_dir)
    tasks_out = []
    trials_out = []
    breakdown = {"final_state": 0, "trajectory": 0, "tool_call": 0}
    tokens = 0
    lab_ms = 0
    turns = 0
    for task in pack["tasks"]:
        hidden = dict(task["hidden"])
        flags = []
        for trial in task["trials"]:
            row = run_trial(policy, pack, task, trial, hidden)
            flags.append(bool(row["ok"]))
            trials_out.append(row)
            tokens += int(row["tokens"])
            lab_ms += int(row["lab_ms"])
            turns += int(row["turns"])
            for kind in row["failures"]:
                breakdown[kind] = breakdown.get(kind, 0) + 1
        rates = task_rates(flags, k=K)
        rates["id"] = task["id"]
        tasks_out.append(rates)
    macro = macro_rates(tasks_out, K)
    all_ok = all(t["successes"] == t["n"] for t in tasks_out)
    return {
        "set": pack_dir.name,
        "notice": NOTICE,
        "shop": pack.get("shop"),
        "k": K,
        "n_tasks": len(tasks_out),
        "n_trials": len(trials_out),
        "pass1": macro["pass1"],
        "pass_at_4": macro["pass_at_k"],
        "pass_hat_4": macro["pass_hat_k"],
        "tasks": tasks_out,
        "trials": [
            {"task_id": r["task_id"], "trial_id": r["trial_id"], "ok": r["ok"], "failures": r["failures"], "tokens": r["tokens"]}
            for r in trials_out
        ],
        "breakdown": breakdown,
        "tokens": tokens,
        "lab_ms": lab_ms,
        "turns": turns,
        "ok": all_ok and macro["pass_hat_k"] == 1.0,
    }
