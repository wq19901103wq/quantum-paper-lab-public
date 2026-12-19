import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import takeno_ideal as ideal


class IdealBoundTests(unittest.TestCase):
    def test_trial_against_power_spectrum(self):
        for degrees, target in ideal.TARGETS:
            row = ideal.bound(degrees, target)
            x = row["trial_x"]
            self.assertTrue(0 < x < 1)
            self.assertAlmostEqual(row["squeezed"], 1 - 4*x/(1+x)**2, 12)
            self.assertAlmostEqual(row["amplified"], 1 + 4*x/(1-x)**2, 12)
            self.assertAlmostEqual(row["squeezed"], math.radians(degrees), 12)

    def test_sparse_phase_errors(self):
        # Zero error 99% of the time, with equal positive and negative excursions.
        for degrees, target in ideal.TARGETS:
            row = ideal.bound(degrees, target)
            q = 0.01 * math.sin(10 * math.radians(degrees))**2
            variance = (1-q)*row["squeezed"] + q*row["amplified"]
            self.assertLess(10 * math.log10(variance), row["minimum_upper_db"])

    def test_both_targets_and_strict_boundary(self):
        self.assertEqual(ideal.TOL_DB, 0.005)
        self.assertEqual(ideal.TARGETS, ((3.9, -8.66), (1.5, -12.81)))
        rows = [ideal.bound(*t) for t in ideal.TARGETS]
        self.assertEqual([r["excluded"] for r in rows], [True, False])
        edge = rows[0]["minimum_upper_db"] + ideal.TOL_DB
        self.assertFalse(ideal.bound(3.9, edge)["excluded"])

    def test_attained_bound(self):
        for degrees, target in ideal.TARGETS:
            row = ideal.bound(degrees, target)
            angle = math.radians(degrees)
            v = math.tan(angle)
            value = v * math.cos(angle)**2 + math.sin(angle)**2 / v
            self.assertAlmostEqual(10 * math.log10(value), row["worst_minimum_db"], 12)
            self.assertLess(row["worst_minimum_db"], row["minimum_upper_db"])
            for weight in (0.001, 0.01, 0.5, 1):
                q = weight * math.sin(angle / math.sqrt(weight))**2
                self.assertLessEqual(q, math.sin(angle)**2 + 1e-15)
