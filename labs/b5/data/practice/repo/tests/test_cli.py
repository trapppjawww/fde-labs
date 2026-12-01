import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quillmeter.cli import count_words, main


class CountTests(unittest.TestCase):
    def test_skips_note_lines(self):
        text = "hello world\n%note secret aside\nagain"
        self.assertEqual(count_words(text), 3)


if __name__ == "__main__":
    unittest.main()
