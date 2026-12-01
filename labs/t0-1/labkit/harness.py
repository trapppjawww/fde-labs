"""Shared pieces for each lab's check.py."""

from __future__ import annotations

import io
import os
import sys
import unittest
from pathlib import Path

from .checks import Result, check_env_example, check_env_not_tracked, check_gitignore, check_precommit_config


def setup_checks(lab: Path) -> list[Result]:
    return [check_gitignore(lab), check_env_example(lab), check_env_not_tracked(lab), check_precommit_config(lab)]


def run_tests(lab: Path, target: str, pattern: str = "test_*.py", name: str | None = None) -> Result:
    """Run the lab's unit tests against LAB_TARGET=target and summarise."""
    old = os.environ.get("LAB_TARGET")
    os.environ["LAB_TARGET"] = target
    lab_s = str(lab)
    if lab_s not in sys.path:
        sys.path.insert(0, lab_s)
    try:
        suite = unittest.defaultTestLoader.discover(str(lab / "tests"), pattern=pattern, top_level_dir=str(lab / "tests"))
        buf = io.StringIO()
        res = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
    finally:
        if old is None:
            os.environ.pop("LAB_TARGET", None)
        else:
            os.environ["LAB_TARGET"] = old
    failed = [str(t).split(" ")[0] for t, _ in res.failures + res.errors]
    ok = res.wasSuccessful()
    detail = f"{res.testsRun - len(failed)}/{res.testsRun} passing" + (f"; failing: {', '.join(failed[:5])}" if failed else "")
    return Result(name or f"tests ({target})", ok, detail)
