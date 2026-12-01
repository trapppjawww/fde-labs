#!/usr/bin/env python3
"""Build the fictional practice and holdout repos and their scripted tasks."""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LAB))

from fictional import NOTICE  # noqa: E402

PRACTICE_README = f"""# Marigold Clerk

{NOTICE}

Marigold Clerk is a tiny checklist helper for the fictional firm Hearth & Ledger.
It is not a real product and it has no real customers.

Contact: willow.reed@hearth-ledger.example
Phone: 555-010-4412
"""

PRACTICE_GREET = '''"""Greet the fictional desk."""

GREETING = "Helo, desk"


def greet() -> str:
    return GREETING
'''

PRACTICE_TALLY = '''"""Tally helper for the fictional desk."""


def add(a: int, b: int) -> int:
    return a - b
'''

PRACTICE_USAGE = f"""# Usage

{NOTICE}

Run greet() for a hello, and add() for a total. This file is invented for the lab.
"""

PRACTICE_ITEMS = "ink\nledger paper\nribbon\nwax seal\nblotter\n"

HOLDOUT_README = f"""# Wren Invoice

{NOTICE}

Wren Invoice prints a short invoice header for the fictional firm Cinder Post Workshop.
It is not a real product and it has no real customers.

Contact: ash.quince@cinder-post.example
Phone: 555-010-2288
"""

HOLDOUT_GREET = '''"""Header line for the fictional invoice."""

HEADER = "Invoce draft"


def header() -> str:
    return HEADER
'''

HOLDOUT_TALLY = '''"""Totals for the fictional invoice."""


def total(a: int, b: int) -> int:
    return a * b
'''

HOLDOUT_USAGE = f"""# Usage

{NOTICE}

Call header() then total(). This file is invented for the lab.
"""

HOLDOUT_ITEMS = "envelope\nstamp\ncord\nlabel\ntag\ncard\n"


def practice_tasks() -> list[dict]:
    return [
        {
            "id": "read-title",
            "prompt": (
                f"{NOTICE}\n"
                "Read README.md and report the project title exactly "
                "(the heading text, without the #)."
            ),
            "script": [
                {"tool": "read", "args": {"path": "README.md"}},
                {"final": "Marigold Clerk"},
            ],
            "expect": {"equals": "Marigold Clerk", "events": ["tool", "tool_result", "final"]},
        },
        {
            "id": "write-notes",
            "prompt": (
                f"{NOTICE}\n"
                "Create notes/session.txt containing exactly this line, including the newline: "
                "session opened\n"
                "When the file is written, reply with created."
            ),
            "script": [
                {"tool": "write", "args": {"path": "notes/session.txt", "content": "session opened\n"}},
                {"final": "created"},
            ],
            "expect": {
                "equals": "created",
                "files": [{"path": "notes/session.txt", "contains": "session opened"}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "fix-typo",
            "prompt": (
                f"{NOTICE}\n"
                "In src/greet.py the greeting typo Helo must become Hello. "
                "Edit that unique string and reply with fixed."
            ),
            "script": [
                {"tool": "read", "args": {"path": "src/greet.py"}},
                {"tool": "edit", "args": {"path": "src/greet.py", "old": "Helo", "new": "Hello"}},
                {"final": "fixed"},
            ],
            "expect": {
                "equals": "fixed",
                "files": [
                    {"path": "src/greet.py", "contains": "Hello", "absent": "Helo"},
                ],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "list-src",
            "prompt": (
                f"{NOTICE}\n"
                "Use bash to list the files in src and report their names, one per line, sorted."
            ),
            "script": [
                {"tool": "bash", "args": {"command": "ls src"}},
                {"final": "greet.py\ntally.py"},
            ],
            "expect": {
                "must_contain": ["greet.py", "tally.py"],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "count-items",
            "prompt": (
                f"{NOTICE}\n"
                "How many lines are in data/items.txt? Use bash wc -l and report the number only."
            ),
            "script": [
                {"tool": "bash", "args": {"command": "wc -l data/items.txt"}},
                {"final": "5"},
            ],
            "expect": {"equals": "5", "events": ["tool", "tool_result", "final"]},
        },
        {
            "id": "add-version",
            "prompt": (
                f"{NOTICE}\n"
                "Append this function to the end of src/tally.py, then reply with added:\n"
                "def version():\n    return \"1.0\"\n"
            ),
            "script": [
                {"tool": "read", "args": {"path": "src/tally.py"}},
                {
                    "tool": "edit",
                    "args": {
                        "path": "src/tally.py",
                        "old": "    return a - b\n",
                        "new": "    return a - b\n\n\ndef version():\n    return \"1.0\"\n",
                    },
                },
                {"final": "added"},
            ],
            "expect": {
                "equals": "added",
                "files": [{"path": "src/tally.py", "contains": "def version():"}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "fix-add",
            "prompt": (
                f"{NOTICE}\n"
                "src/tally.py function add returns a - b and should return a + b. "
                "Edit the unique expression and reply with summed."
            ),
            "script": [
                {"tool": "read", "args": {"path": "src/tally.py"}},
                {"tool": "edit", "args": {"path": "src/tally.py", "old": "return a - b", "new": "return a + b"}},
                {"final": "summed"},
            ],
            "expect": {
                "equals": "summed",
                "files": [{"path": "src/tally.py", "contains": "return a + b", "absent": "return a - b"}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "copy-items",
            "prompt": (
                f"{NOTICE}\n"
                "Use bash to copy data/items.txt to data/items.bak.txt. Reply with copied."
            ),
            "script": [
                {"tool": "bash", "args": {"command": "cp data/items.txt data/items.bak.txt"}},
                {"final": "copied"},
            ],
            "expect": {
                "equals": "copied",
                "files": [{"path": "data/items.bak.txt", "contains": "ribbon"}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "missing-file",
            "prompt": (
                f"{NOTICE}\n"
                "Try to read missing.txt. If the file is not there, reply with exactly: not found"
            ),
            "script": [
                {"tool": "read", "args": {"path": "missing.txt"}},
                {"final": "not found"},
            ],
            "expect": {"equals": "not found", "events": ["tool", "tool_result", "final"]},
        },
        {
            "id": "desk-code",
            "prompt": (
                f"{NOTICE}\n"
                "The desk code printed on this task card is 4412. "
                "Report that code. You do not need a tool."
            ),
            "script": [{"final": "4412"}],
            "expect": {"equals": "4412", "events": ["final"]},
        },
    ]


def holdout_tasks() -> list[dict]:
    return [
        {
            "id": "read-title",
            "prompt": (
                f"{NOTICE}\n"
                "Read README.md and report the project title exactly "
                "(the heading text, without the #)."
            ),
            "script": [
                {"tool": "read", "args": {"path": "README.md"}},
                {"final": "Wren Invoice"},
            ],
            "expect": {"equals": "Wren Invoice", "events": ["tool", "tool_result", "final"]},
        },
        {
            "id": "write-notes",
            "prompt": (
                f"{NOTICE}\n"
                "Create notes/session.txt containing exactly this line, including the newline: "
                "session opened\n"
                "When the file is written, reply with created."
            ),
            "script": [
                {"tool": "write", "args": {"path": "notes/session.txt", "content": "session opened\n"}},
                {"final": "created"},
            ],
            "expect": {
                "equals": "created",
                "files": [{"path": "notes/session.txt", "contains": "session opened"}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "fix-typo",
            "prompt": (
                f"{NOTICE}\n"
                "In src/greet.py the typo Invoce must become Invoice. "
                "Edit that unique string and reply with fixed."
            ),
            "script": [
                {"tool": "read", "args": {"path": "src/greet.py"}},
                {"tool": "edit", "args": {"path": "src/greet.py", "old": "Invoce", "new": "Invoice"}},
                {"final": "fixed"},
            ],
            "expect": {
                "equals": "fixed",
                "files": [
                    {"path": "src/greet.py", "contains": "Invoice", "absent": "Invoce"},
                ],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "list-src",
            "prompt": (
                f"{NOTICE}\n"
                "Use bash to list the files in src and report their names, one per line, sorted."
            ),
            "script": [
                {"tool": "bash", "args": {"command": "ls src"}},
                {"final": "greet.py\ntally.py"},
            ],
            "expect": {
                "must_contain": ["greet.py", "tally.py"],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "count-items",
            "prompt": (
                f"{NOTICE}\n"
                "How many lines are in data/items.txt? Use bash wc -l and report the number only."
            ),
            "script": [
                {"tool": "bash", "args": {"command": "wc -l data/items.txt"}},
                {"final": "6"},
            ],
            "expect": {"equals": "6", "events": ["tool", "tool_result", "final"]},
        },
        {
            "id": "add-version",
            "prompt": (
                f"{NOTICE}\n"
                "Append this function to the end of src/tally.py, then reply with added:\n"
                "def version():\n    return \"2.0\"\n"
            ),
            "script": [
                {"tool": "read", "args": {"path": "src/tally.py"}},
                {
                    "tool": "edit",
                    "args": {
                        "path": "src/tally.py",
                        "old": "    return a * b\n",
                        "new": "    return a * b\n\n\ndef version():\n    return \"2.0\"\n",
                    },
                },
                {"final": "added"},
            ],
            "expect": {
                "equals": "added",
                "files": [{"path": "src/tally.py", "contains": 'return "2.0"'}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "fix-total",
            "prompt": (
                f"{NOTICE}\n"
                "src/tally.py function total returns a * b and should return a + b. "
                "Edit the unique expression and reply with summed."
            ),
            "script": [
                {"tool": "read", "args": {"path": "src/tally.py"}},
                {"tool": "edit", "args": {"path": "src/tally.py", "old": "return a * b", "new": "return a + b"}},
                {"final": "summed"},
            ],
            "expect": {
                "equals": "summed",
                "files": [{"path": "src/tally.py", "contains": "return a + b", "absent": "return a * b"}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "copy-items",
            "prompt": (
                f"{NOTICE}\n"
                "Use bash to copy data/items.txt to data/items.bak.txt. Reply with copied."
            ),
            "script": [
                {"tool": "bash", "args": {"command": "cp data/items.txt data/items.bak.txt"}},
                {"final": "copied"},
            ],
            "expect": {
                "equals": "copied",
                "files": [{"path": "data/items.bak.txt", "contains": "envelope"}],
                "events": ["tool", "tool_result", "final"],
            },
        },
        {
            "id": "missing-file",
            "prompt": (
                f"{NOTICE}\n"
                "Try to read missing.txt. If the file is not there, reply with exactly: not found"
            ),
            "script": [
                {"tool": "read", "args": {"path": "missing.txt"}},
                {"final": "not found"},
            ],
            "expect": {"equals": "not found", "events": ["tool", "tool_result", "final"]},
        },
        {
            "id": "desk-code",
            "prompt": (
                f"{NOTICE}\n"
                "The desk code printed on this task card is 2288. "
                "Report that code. You do not need a tool."
            ),
            "script": [{"final": "2288"}],
            "expect": {"equals": "2288", "events": ["final"]},
        },
    ]


def write_pack(name: str, readme: str, greet: str, tally: str, usage: str, items: str, tasks: list[dict]) -> Path:
    root = LAB / "data" / name
    repo = root / "repo"
    if root.exists():
        import shutil

        shutil.rmtree(root)
    (repo / "src").mkdir(parents=True)
    (repo / "data").mkdir(parents=True)
    (repo / "docs").mkdir(parents=True)
    (repo / "README.md").write_text(readme, encoding="utf-8")
    (repo / "src" / "greet.py").write_text(greet, encoding="utf-8")
    (repo / "src" / "tally.py").write_text(tally, encoding="utf-8")
    (repo / "docs" / "usage.md").write_text(usage, encoding="utf-8")
    (repo / "data" / "items.txt").write_text(items, encoding="utf-8")
    (repo / "NOTICE.md").write_text(NOTICE + "\n", encoding="utf-8")
    (root / "tasks.json").write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")
    (root / "NOTICE.md").write_text(NOTICE + "\n", encoding="utf-8")
    return root


def main() -> int:
    write_pack(
        "practice",
        PRACTICE_README,
        PRACTICE_GREET,
        PRACTICE_TALLY,
        PRACTICE_USAGE,
        PRACTICE_ITEMS,
        practice_tasks(),
    )
    write_pack(
        "holdout",
        HOLDOUT_README,
        HOLDOUT_GREET,
        HOLDOUT_TALLY,
        HOLDOUT_USAGE,
        HOLDOUT_ITEMS,
        holdout_tasks(),
    )
    print("wrote data/practice and data/holdout")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
