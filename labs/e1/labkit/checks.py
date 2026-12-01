"""Reusable setup checks for every lab's harness (check.py)."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

# Values in .env.example must be empty, a <placeholder>, or a plain setting.
_SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD)$")
_PLACEHOLDER = re.compile(r"^(|<[^>]*>|your[-_].*|changeme|xxx+)$", re.IGNORECASE)


@dataclass
class Result:
    name: str
    ok: bool | None  # None = skipped / informational
    detail: str = ""


def _git(lab: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=lab, capture_output=True, text=True)


def in_git_repo(lab: Path) -> bool:
    return shutil.which("git") is not None and _git(lab, "rev-parse", "--is-inside-work-tree").returncode == 0


def check_gitignore(lab: Path) -> Result:
    if not in_git_repo(lab):
        return Result(".gitignore protects .env", False, "Not inside a git repo. Run `git init` (or fork/clone the repo) first.")
    must_ignore = [".env", ".env.local", ".env.production"]
    must_keep = [".env.example"]
    bad = []
    for name in must_ignore:
        if _git(lab, "check-ignore", "-q", "--no-index", name).returncode != 0:
            bad.append(f"{name} is NOT ignored")
    for name in must_keep:
        if _git(lab, "check-ignore", "-q", "--no-index", name).returncode == 0:
            bad.append(f"{name} is ignored (it should be committed)")
    if bad:
        return Result(".gitignore protects .env", False, "; ".join(bad))
    return Result(".gitignore protects .env", True, ".env and .env.* ignored; .env.example kept")


def check_env_example(lab: Path) -> Result:
    path = lab / ".env.example"
    if not path.is_file():
        return Result(".env.example has placeholders only", False, "missing .env.example")
    problems = []
    for i, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        value = value.strip().strip("'\"")
        if _SECRET_NAME.search(name.strip()) and not _PLACEHOLDER.match(value):
            problems.append(f"line {i}: {name.strip()} has a value; secrets belong in .env only")
    if problems:
        return Result(".env.example has placeholders only", False, "; ".join(problems))
    return Result(".env.example has placeholders only", True, "no secret values")


def check_env_not_tracked(lab: Path) -> Result:
    if not in_git_repo(lab):
        return Result(".env is not committed", None, "skipped (not a git repo)")
    tracked = _git(lab, "ls-files", "--", ".env", ".env.*").stdout.split()
    tracked = [t for t in tracked if not t.endswith(".env.example")]
    if tracked:
        return Result(".env is not committed", False, f"tracked by git: {', '.join(tracked)}. Revoke any key in it NOW (L.2), then `git rm --cached`.")
    return Result(".env is not committed", True, "no .env files tracked")


def check_precommit_config(lab: Path) -> Result:
    for base in [lab, *lab.parents]:
        cfg = base / ".pre-commit-config.yaml"
        if cfg.is_file():
            ok = "gitleaks" in cfg.read_text(encoding="utf-8")
            return Result("pre-commit secret scan configured", ok, str(cfg.relative_to(base.parent)) if ok else "config has no gitleaks hook")
        if (base / ".git").exists():
            break
    return Result("pre-commit secret scan configured", False, "no .pre-commit-config.yaml found")


def check_hook_installed(lab: Path) -> Result:
    if not in_git_repo(lab):
        return Result("pre-commit hook installed (optional)", None, "skipped (not a git repo)")
    hooks_dir = _git(lab, "rev-parse", "--git-path", "hooks").stdout.strip()
    hook = (lab / hooks_dir / "pre-commit") if hooks_dir else None
    if hook and hook.is_file() and ("gitleaks" in hook.read_text(errors="ignore") or "pre-commit" in hook.read_text(errors="ignore")):
        return Result("pre-commit hook installed (optional)", True, "hook present")
    return Result("pre-commit hook installed (optional)", None, "not installed (optional): `pre-commit install` or `bash scripts/install-hook.sh`")


def print_results(results: list[Result]) -> bool:
    width = max(len(r.name) for r in results) + 2
    all_ok = True
    for r in results:
        mark = {True: "PASS", False: "FAIL", None: "info"}[r.ok]
        if r.ok is False:
            all_ok = False
        print(f"  [{mark}] {r.name.ljust(width)} {r.detail}")
    return all_ok
