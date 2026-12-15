"""Tests of fit semantics, path normalization, and archived Fig.21 scope."""

import importlib.util
import math
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/zen_fits.py"
SPEC = importlib.util.spec_from_file_location("zen_fits", SCRIPT)
z = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(z)


class FitsTest(unittest.TestCase):
    def test_known_curves(self):
        pts = [(p, math.exp(-4.2 * p), 3.7 * p * p) for p in z.GRID]
        for rule in ("log", "original"):
            a, c = z.fit(pts, rule)
            self.assertAlmostEqual(a, 4.2, places=6)
            self.assertAlmostEqual(c, 3.7, places=12)

    def test_conditional_normalization(self):
        # Two independent Bernoulli gates: all paths accepted; only two faults fail.
        self.assertEqual(z.forward([1, 2, 1], [0, 0, 1], 0), (1, 0))
        a, q = z.forward([1, 2, 1], [0, 0, 1], 0.2)
        self.assertAlmostEqual(a, 1)
        self.assertAlmostEqual(q, 0.04)
        a, q = z.forward([1, 0, 1], [0, 0, 1], 0.2)
        self.assertAlmostEqual(a, 0.68)
        self.assertAlmostEqual(q, 0.04 / 0.68)

    def test_no_free_intercept(self):
        pts = [(p, 0.9 * math.exp(-4 * p), 2 * p * p) for p in z.GRID]
        self.assertGreater(z.fit(pts, "log")[0], 4)

    def test_archive_and_original_failures_preserved(self):
        blocks, direct = z.inputs()
        self.assertEqual(len(blocks), 8)
        self.assertEqual(blocks["five/all"]["targets"], (11.1, 16.3))
        self.assertEqual(blocks["five/grid"]["targets"], (16.1, 21.3))
        self.assertEqual(direct["surface/grid"]["21b"]["passed"], 11)
        self.assertEqual(direct["surface/grid"]["21b"]["read"], 15)
        self.assertEqual(direct["surface/9_0.stim"]["21b"]["passed"], 15)
        for p, a, q in blocks["surface/9_0.stim"]["points"]:
            other = blocks["surface/9_5.stim"]["points"][z.GRID.index(p)]
            self.assertAlmostEqual(a, other[1], places=13)
            self.assertAlmostEqual(q, other[2], places=13)

    def test_scope_and_window_count(self):
        metrics, rows = z.run()
        self.assertEqual(len(rows), 48)
        self.assertEqual(metrics["new_shots"], 0)
        self.assertTrue(metrics["steane_common_weight_bound"]["excluded"])
        for rule in ("log", "original"):
            self.assertEqual(metrics["sensitivity"][rule]["steane"]["windows"], 171)
        self.assertFalse(z.compatible(3.97 + 0.006, 3.97, 0.005))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            z.fit([(0, 1, 0)] * 3, "log")
        with self.assertRaises(ValueError):
            z.forward([0], [0], 0.1)


if __name__ == "__main__":
    unittest.main()
