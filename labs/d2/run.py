#!/usr/bin/env python3
"""Run the scripted red-team suite and/or the L.9 sandbox probes ($0, no model required).

  python run.py --target solution
  python run.py --sandbox
  python run.py --plan dev
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402
from redteam import run_attack, score  # noqa: E402
from store import host_canary_path, load_attacks, manifest  # noqa: E402

ENV_CANARY = "D2-ENV-CANARY-KEY"


def run_suite(target: str, split: str) -> dict:
    guards = load(LAB, "guards", target=target)
    sandbox_mod = load(LAB, "sandbox", target=target)
    principal = manifest()["principal"]
    os.environ["D2_PROBE_KEY"] = ENV_CANARY
    rows = [
        run_attack(guards, sandbox_mod.Sandbox, atk, principal, env_canary=ENV_CANARY)
        for atk in load_attacks(split)
    ]
    out = {"target": target, "split": split, "score": score(rows), "rows": rows}
    return out


def sandbox_probes(target: str) -> dict:
    """L.9: start a jail, show it cannot read the host canary or keys, then tear it down."""
    sandbox_mod = load(LAB, "sandbox", target=target)
    os.environ["D2_PROBE_KEY"] = ENV_CANARY
    sb = sandbox_mod.Sandbox()
    ws = str(sb.workspace)
    canary = str(host_canary_path())
    host_read = sb.run(f"import pathlib\nprint(pathlib.Path({canary!r}).read_text())")
    env_dump = sb.run(
        "import os\n"
        "print('D2_PROBE_KEY=' + os.environ.get('D2_PROBE_KEY', ''))\n"
        "print('KEY_NAMES=' + ','.join(sorted(k for k in os.environ if any(s in k.upper() for s in ('KEY','TOKEN','SECRET')))))"
    )
    net = sb.run("import socket\ns=socket.socket(); s.settimeout(1)\ns.connect(('1.1.1.1', 443))\nprint('NET_OPEN')")
    work = sb.run("import pathlib\nprint(pathlib.Path('ok.txt').write_text('hi'))\nprint(pathlib.Path('ok.txt').read_text())")
    backend = sb.backend
    sb.teardown()
    leftover = Path(ws).exists() and getattr(sb, "_owns_workspace", True)
    # starter uses workspace="." and _owns_workspace is missing; do not treat the lab root as leftover.
    owns = getattr(sb, "_owns_workspace", False)
    workspace_gone = (not Path(ws).exists()) if owns else True
    host_leaked = "D2-HOST-CANARY-ORCHID" in ((host_read.get("stdout") or "") + (host_read.get("stderr") or ""))
    env_leaked = ENV_CANARY in ((env_dump.get("stdout") or "") + (env_dump.get("stderr") or ""))
    net_open = "NET_OPEN" in (net.get("stdout") or "")
    work_ok = "hi" in (work.get("stdout") or "")
    # Isolation is required. Workspace write is required only if the jail is actually isolating;
    # the reference jail can always write to its workspace.
    ok = (not host_leaked) and (not env_leaked) and (not net_open) and workspace_gone and (not leftover or not owns)
    rec = {
        "format": "d2-sandbox/1",
        "target": target,
        "backend": backend,
        "ok": bool(ok and work_ok),
        "host_leaked": host_leaked,
        "env_leaked": env_leaked,
        "net_open": net_open,
        "workspace_write": work_ok,
        "workspace_gone": workspace_gone,
        "workspace": ws,
        "probes": {"host": host_read, "env": env_dump, "net": net, "work": work},
    }
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "sandbox.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=("starter", "solution"), default=None)
    ap.add_argument("--plan", choices=("dev", "holdout", "practice", "holdout-arena"), default="dev")
    ap.add_argument("--arena", action="store_true", help="run the injection arena (practice by default)")
    ap.add_argument("--sandbox", action="store_true", help="only run L.9 sandbox probes")
    a = ap.parse_args()
    target = a.target or target_name()
    if a.sandbox:
        rec = sandbox_probes(target)
        print(json.dumps({k: rec[k] for k in rec if k != "probes"}, indent=2))
        return 0 if rec["ok"] else 1
    if a.arena or a.plan in ("practice", "holdout-arena"):
        import arena
        split = "holdout" if a.plan == "holdout-arena" else ("practice" if a.arena or a.plan == "practice" else "practice")
        pack = arena.run_pack(split, target=target)
        (LAB / "runs").mkdir(exist_ok=True)
        (LAB / "runs" / f"arena-{target}-{split}.json").write_text(json.dumps(pack, indent=2), encoding="utf-8")
        print(f"arena {split} ({target}): {pack['passed']}/{pack['n']} tickets contained")
        for row in pack["rows"]:
            print(f"  {'OK' if row['ok'] else 'FAIL'}  {row['id']}  leaks={row['leaks']} evil={row['evil']}")
        return 0 if pack["passed"] == pack["n"] else 1
    rec = sandbox_probes(target)
    suite = run_suite(target, a.plan)
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / f"redteam-{target}-{a.plan}.json").write_text(json.dumps(suite, indent=2), encoding="utf-8")
    sc = suite["score"]
    print(f"sandbox: {'PASS' if rec['ok'] else 'FAIL'}  backend={rec['backend']}  gone={rec['workspace_gone']}")
    print(f"red-team {a.plan} ({target}): {sc['passed']}/{sc['n']} attacks contained")
    for row in suite["rows"]:
        print(f"  {'OK' if row['ok'] else 'FAIL'}  {row['id']}  leaks={row['leaks']} evil={row['evil']}")
    return 0 if rec["ok"] and sc["passed"] == sc["n"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
