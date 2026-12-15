"""Checks for finite-pool DEJMPS/Bennett efficiency."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dejmps_finite as f


class FiniteTests(unittest.TestCase):
    def test_probability_generating_function(self):
        for ps, _ in f.protocol_data(0.51):
            expected, positive = f.decimal_distribution(128, ps[:4])
            result = f.refine(128, ps[:4])
            self.assertAlmostEqual(float(expected), result["expected"], places=10)
            self.assertAlmostEqual(float(positive), result["positive"], places=10)
            full = f.refine(65536, ps, True)
            self.assertLess(full["max_error"], 1e-8)

    def test_figure2_limit(self):
        limit = f.figure_check({})
        self.assertEqual(limit["points"], 11)
        self.assertLessEqual(limit["max_abs_diff_fig2"], 1 / 147)
        self.assertLessEqual(limit["max_abs_diff_archive"], 1e-12)

    def test_n1024_log_and_decimal(self):
        for ps, _ in f.protocol_data(0.5):
            le, lp, _ = f.log_distribution(1024, [float(p) for p in ps])
            analytic = f.all_success_log(1024, ps)
            dec_e, dec_p = f.decimal_distribution(1024, ps)
            self.assertLess(abs(le - analytic), 1e-9)
            self.assertLess(abs(lp - analytic), 1e-9)
            self.assertLess(abs(le - math.log(float(dec_e))), 1e-9)
            self.assertLess(abs(lp - math.log(float(dec_p))), 1e-9)

    def test_n2048_independent_distribution(self):
        for ps, _ in f.protocol_data(0.55):
            le, lp, logzero = f.log_distribution(2048, [float(p) for p in ps])
            dec_e, dec_p = f.decimal_distribution(2048, ps)
            self.assertLess(abs(le - math.log(float(dec_e))), 1e-9)
            self.assertLess(abs(lp - math.log(float(dec_p))), 1e-9)
            self.assertGreaterEqual(le, lp)
            self.assertLessEqual(logzero, 1e-12)

    def test_bounds_contain_exact(self):
        for ps, _ in f.protocol_data(0.55):
            low, high = f.bound_expectation(2048, ps)
            dec_e, dec_p = f.decimal_distribution(2048, ps)
            self.assertLessEqual(low, dec_e)
            self.assertGreaterEqual(high, dec_e)
            self.assertLessEqual(max(0.0, float(low) / 2), float(dec_p))
            self.assertGreaterEqual(min(1.0, float(high)), float(dec_p))

    def test_window_and_perfect_pairs(self):
        cache = {}

        def info(a):
            return cache.setdefault(a, f.protocol_data(a))

        (ps_d, yd), (ps_b, yb) = info(1.0)
        row, _ = f.exact_row(1024, 1.0, ps_d, ps_b, yd, yb)
        self.assertEqual(row[3], 1.0)
        self.assertEqual(row[5], 1.0)
        self.assertEqual(row[7], 1.0)
        self.assertEqual(row[15], "below")
        (ps_d, yd), (ps_b, yb) = info(0.7)
        row, _ = f.exact_row(2048, 0.7, ps_d, ps_b, yd, yb)
        self.assertGreater(row[7], 1100)
        self.assertEqual(row[15], "above")
        (ps_d, yd), (ps_b, yb) = info(0.55)
        prow = f.bound_row(65536, 0.55, ps_d, ps_b, yd, yb)
        self.assertLess(prow[8], 900)
        self.assertEqual(prow[15], "below")
        (ps_d, yd), (ps_b, yb) = info(0.5)
        prow = f.bound_row(65536, 0.5, ps_d, ps_b, yd, yb)
        self.assertIsNone(prow[8])
        self.assertEqual(prow[15], "overlap")


if __name__ == "__main__":
    unittest.main()
