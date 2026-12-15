"""Regression tests for historical BP decoding and the physical-qubit census."""

import sys
from pathlib import Path
import unittest
import importlib.util

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_versions as g


class VersionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = g.analyze()

    def test_truth_bit_and_syndrome_are_different(self):
        row = dict(
            masks=[1, 4096] + list(range(2, 59)), priors=[0.25, 0.125] + [0.0] * 57
        )
        probs = g.probability(row)
        self.assertAlmostEqual(g.failure(probs, bytes(4096)), 0.125)
        flip = bytes([0, 1]) + bytes(4094)
        self.assertAlmostEqual(g.failure(probs, flip), 0.3125)
        self.assertEqual(g.changed(probs, bytes(4096), flip), (1, 0.25))

    def test_bit_order(self):
        self.assertEqual(
            g.decode({"lookup": "81" + "00" * 511})[:8], bytes([1, 0, 0, 0, 0, 0, 0, 1])
        )
        with self.assertRaises(ValueError):
            g.decode({"lookup": "80"})

    def test_duplicate_missing(self):
        with self.assertRaises(ValueError):
            g.grid([{"p": x} for x in g.GRID[1:] + [g.GRID[1]]])

    def test_both_releases(self):
        stats = self.results["statistics"]
        self.assertEqual(
            [
                stats[k]["within"]
                for k in ("z_3000", "z_1000", "z_restored", "z_v2_old", "z_v2_restored")
            ],
            [4, 4, 14, 12, 0],
        )
        self.assertEqual(self.results["shots_added"], 1120000)
        self.assertLess(max(abs(r["z"]) for r in self.results["rows"]), 3)
        self.assertTrue(all(r["changed_mass"] >= 0 for r in self.results["rows"]))

    def test_table(self):
        self.assertFalse(self.results["table1_original_pass"])
        self.assertTrue(self.results["table1_full_idle_pass"])
        x = self.results["table1"][-1]
        self.assertAlmostEqual(x["local"], g.rate(8583 / 80000))
        self.assertAlmostEqual(x["delta"], x["local"] - g.rate(8536 / 80000))

    @unittest.skipUnless(
        importlib.util.find_spec("stim") and importlib.util.find_spec("torch"),
        "needs simulation dependencies",
    )
    def test_noise_only_on_idle_targets(self):
        import stim
        from sample_graphqec_idle import fill_idles

        c = stim.Circuit(
            "R 0 1 2 3\nCX 1 2\nDEPOLARIZE1(.01) 0\nTICK\nDEPOLARIZE1(.02) 1"
        )
        x, missing = fill_idles(c)
        self.assertEqual(missing, {3: 1})
        self.assertEqual(x[2], stim.Circuit("DEPOLARIZE1(.01) 0 3")[0])
        self.assertEqual(x[-1], c[-1])
        self.assertEqual(fill_idles(x), (x, {}))
        with self.assertRaises(ValueError):
            fill_idles(stim.Circuit("CX 1 2\nDEPOLARIZE1(.01) 1"))


if __name__ == "__main__":
    unittest.main()
