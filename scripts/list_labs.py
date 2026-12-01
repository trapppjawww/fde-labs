#!/usr/bin/env python3
"""Print the lab folders as a JSON array (used by CI to build its matrix)."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent / "labs"
print(json.dumps(sorted(p.name for p in root.iterdir() if (p / "check.py").is_file())))
