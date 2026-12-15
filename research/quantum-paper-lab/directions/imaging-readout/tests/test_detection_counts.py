"""Tests for Fig. 11 paper-marker integer-count feasibility."""

from pathlib import Path
import math
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import detection_counts as dc


class CountTests(unittest.TestCase):
    def test_reference_and_interval(self):
        ref = dc.load_reference()
        self.assertEqual(len(ref), 80)
        p, low, high, ppd = ref[(20, "GNS", "FP")]
        self.assertAlmostEqual(p, 0.008780013062, places=10)
        self.assertAlmostEqual(
            ppd * math.log10(high / low), 2 * dc.HALF_WIDTH_PT, places=10
        )
        self.assertEqual(dc.has_integer(0.2, 0.3, 10), (2, 3))
        self.assertEqual(dc.has_integer(0.21, 0.29, 10), (3, 2))
        n, k, off = dc.point_stats((0.1, 0.09, 0.11, 10.0), 100)
        self.assertEqual((n, k), (3, 10))
        self.assertAlmostEqual(off, 0.0, places=12)

    def test_archives_share_denominators(self):
        loc = dc.load_denominators()
        self.assertEqual(len(loc), 8)
        self.assertEqual(loc[20], (71786, 88214))
        self.assertEqual(loc[40], (72158, 87842))

    def test_two_denominator_hypotheses(self):
        ref = dc.load_reference()
        loc = dc.load_denominators()
        n, k, off = dc.point_stats(ref[(20, "GNS", "FP")], 80000)
        self.assertEqual((n, k), (20, 702))
        self.assertLess(abs(off), dc.HALF_WIDTH_PT)
        n, k, off = dc.point_stats(ref[(40, "RL", "FN")], loc[40][1])
        self.assertEqual((n, k), (0, 19))
        self.assertGreater(abs(off), dc.HALF_WIDTH_PT)
        self.assertAlmostEqual(off, 0.2022, places=3)
        n, k, _ = dc.point_stats(ref[(35, "GNS", "FP")], loc[35][0])
        self.assertEqual((n, k), (0, 7))

    def test_envelopes(self):
        metrics, half, local = dc.analyse(dc.load_reference(), dc.load_denominators())
        common = metrics["same_denominator_8_exposures"]
        self.assertEqual(
            (common["groups"], common["lo"], common["hi"], common["total"]),
            (1, 79169, 81169, 2001),
        )
        self.assertEqual(metrics["half_80000"]["unreachable"], 0)
        self.assertEqual(metrics["local_denominators"]["unreachable"], 11)
        self.assertEqual(metrics["strongest"]["min_exposure"], [40, 2219])
        self.assertEqual(metrics["strongest"]["common_lo_guard"], ["40/FP/Wiener"])
        self.assertEqual(metrics["strongest"]["common_hi_guard"], ["35/FP/RL"])
        self.assertEqual((len(half), len(local)), (80, 80))


if __name__ == "__main__":
    unittest.main()
