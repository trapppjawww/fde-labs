"""The reference patterns replay their real recordings ($0) and reproduce the reference table."""

import json
import os
import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from labkit.target import target_name  # noqa: E402


@unittest.skipUnless(target_name() == "solution", "your patterns are graded on a live/local model: python eval.py")
class Recorded(unittest.TestCase):
    def test_reference_table_replays_exactly(self):
        import common
        import eval as ev

        ref = json.loads((LAB / "data" / "reference-qwen2.5-3b.json").read_text())
        old = os.environ.get("LAB_PROVIDER")
        os.environ["LAB_PROVIDER"] = "recorded"
        common._settings = None
        common.set_backend(None)
        try:
            rows = ev.run("solution", list(ev.PATTERNS), None, quiet=True)
        finally:
            common._settings = None
            if old is None:
                os.environ.pop("LAB_PROVIDER", None)
            else:
                os.environ["LAB_PROVIDER"] = old
        for key, r in ref["rows"].items():
            self.assertEqual(rows[key]["pass_pct"], r["pass_pct"], key)
            self.assertEqual(rows[key]["calls_per_case"], r["calls_per_case"], key)
            self.assertEqual(rows[key]["tokens_per_case"], r["tokens_per_case"], key)


if __name__ == "__main__":
    unittest.main()
