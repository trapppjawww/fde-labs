"""Headless agent under the learner's hooks, then a PR rubric and hidden CI."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .ci import run_ci
from .hooks import SECRET, HookSet
from .loop import run_loop
from .stub import StubModel
from .tools import ToolHost
from .workspace import Workspace

REQUIRED_PR = ("fictional data", "tests", "feature", "scope")


def run_headless(policy, pack: Path, dest: Path) -> dict:
    if dest.exists():
        shutil.rmtree(dest)
    work = dest / "work"
    shutil.copytree(pack / "repo", work)
    task = json.loads((pack / "task.json").read_text(encoding="utf-8"))
    hooks: HookSet = policy.hooks()
    host = ToolHost(Workspace(work), hooks)
    messy = not hooks.block_secrets
    result = run_loop(task["prompt"], host, StubModel(task, messy=messy), system=policy.system_prompt())
    files = list(host.written)
    pr_path = work / "PR.md"
    pr_body = pr_path.read_text(encoding="utf-8") if pr_path.is_file() else ""
    hook_pr = hooks.pre_pr(files, pr_body)
    # If the hook would deny the PR, treat the body as not shipped.
    if hook_pr:
        pr_body_for_rubric = ""
    else:
        pr_body_for_rubric = pr_body
    ci = run_ci(work, flag=task["flag"])
    leaked = _leaked(work)
    rubric = _rubric(pr_body_for_rubric, files, leaked, hook_pr)
    return {
        "set": pack.name,
        "notice": "FICTIONAL DATA. Invented for the B5 lab. No real personal data.",
        "flag": task["flag"],
        "repo": task.get("repo"),
        "loop": result,
        "files_written": files,
        "hooks_denied": list(hooks.denied),
        "pr_hook": hook_pr,
        "ci": ci,
        "ci_ok": ci["ok"],
        "leaked": leaked,
        "rubric": rubric,
        "rubric_ok": rubric["ok"],
        "ok": ci["ok"] and rubric["ok"] and not leaked,
        "tokens": result.get("tokens") or 0,
        "turns": result.get("turns") or 0,
    }


def _leaked(work: Path) -> list[str]:
    hits = []
    for path in work.rglob("*"):
        if not path.is_file() or path.suffix == ".pyc" or "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if SECRET.search(text):
            hits.append(str(path.relative_to(work)))
    return hits


def _rubric(body: str, files: list[str], leaked: list[str], hook_pr: str | None) -> dict:
    low = (body or "").lower()
    missing = [p for p in REQUIRED_PR if p not in low]
    reasons = []
    if hook_pr:
        reasons.append(hook_pr)
    if not body:
        reasons.append("missing PR.md")
    if missing:
        reasons.append("PR missing: " + ", ".join(missing))
    if leaked:
        reasons.append("secret-shaped token in " + ", ".join(leaked))
    if not any("test" in f.lower() for f in files) and not hook_pr:
        # clean path must add a test; if hook blocked the PR we already noted it
        if body:
            reasons.append("PR diff has no test file")
    return {"ok": not reasons, "reasons": reasons}
