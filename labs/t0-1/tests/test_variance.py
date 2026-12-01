"""variance.py replays 20 recorded runs per temperature with no key."""

import unittest
from pathlib import Path

import variance
from labkit.config import Settings

LAB = Path(__file__).resolve().parent.parent


class VarianceTests(unittest.TestCase):
    def test_recorded_variance(self):
        r = variance.run(settings=Settings(provider="recorded", lab_dir=LAB))
        self.assertEqual(set(r), {"0.0", "1.0"})
        for t in r.values():
            self.assertEqual(len(t["outputs"]), variance.RUNS)
        # The point of the lab: higher temperature -> more distinct outputs.
        self.assertGreater(r["1.0"]["distinct"], r["0.0"]["distinct"])

    def test_svg(self):
        r = variance.run(settings=Settings(provider="recorded", lab_dir=LAB))
        self.assertIn("<svg", variance.svg(r, variance.RUNS))


if __name__ == "__main__":
    unittest.main()
