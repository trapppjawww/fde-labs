import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from inktally.cli import count_lines


class CountTests(unittest.TestCase):
    def test_counts_lines(self):
        self.assertEqual(count_lines("a\nb\n"), 2)


if __name__ == "__main__":
    unittest.main()
