"""Tests for the continuous-phase Fig. 3D lower bound."""

import json
import math
import sys
import unittest
from fractions import Fraction
from pathlib import Path

CONTROL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CONTROL / "scripts"))
import neutral_continuum as nc
import neutral_motion_grid as grid

METRICS = CONTROL / "results/neutral-continuum-20261216/metrics.json"


class NeutralContinuumTests(unittest.TestCase):
    def test_hermite_cubic_integral_exact(self):
        coeffs = [Fraction(-2, 3), Fraction(5, 2), Fraction(-3, 4), Fraction(7, 5)]
        c = [Fraction(0)] * 7
        for i in range(4):
            for j in range(4):
                c[i + j] += coeffs[i] * coeffs[j]
        exact = sum(c[k] / (k + 1) for k in range(7))
        got = nc.hermite_b_integral(*(float(x) for x in coeffs))
        self.assertAlmostEqual(got, float(exact), places=14)

    def test_single_atom_matches_bright_run(self):
        a, dt, phase = 1.0, 0.1, 0.3
        out = nc.integrate_single(a, dt, phase)
        ref = grid.bright_run(a, dt, 1, phase)[0]
        self.assertLess(abs(out["loss"] - ref), 1e-7)
        self.assertGreater(out["loss_error"], 0.0)
        self.assertLess(out["loss_error"], 1e-3)
        self.assertAlmostEqual(out["lower"], out["loss"] - out["loss_error"], places=15)
        self.assertLessEqual(out["lower"], out["loss"])

    def test_residual_bound_covers_dense_samples(self):
        out = nc.integrate_single(1.0, 0.2, 1.3, dense=True)
        self.assertGreater(out["dense_max"], 0.0)
        self.assertLess(out["dense_max"], out["residual_bound"])
        self.assertLess(out["dense_ratio"], 1.0)

    def test_n2_mixture_matches_single_active_decomposition(self):
        a, dt = 1.0, 0.1
        p1, p2 = 0.2, 1.1
        l1 = grid.bright_run(a, dt, 1, p1)[0]
        l2 = grid.bright_run(a, dt, 1, p2)[0]
        rows = grid.branch_system(a, dt, [p1, p2, 0.0, 0.0, 0.0], 4)
        self.assertEqual(len(rows), 4)
        self.assertEqual(rows[0][6], 0.0)
        self.assertAlmostEqual(rows[1][6], l1, places=13)
        self.assertAlmostEqual(rows[2][6], l2, places=13)
        self.assertGreater(rows[3][6], 0.0)
        mixed = math.fsum(r[6] for r in rows) / 4.0
        self.assertGreaterEqual(mixed + 1e-12, (l1 + l2) / 4.0)
        self.assertTrue(math.isfinite(mixed))

    def test_all_subsets_analytic(self):
        refs, tol = grid.load_references()
        cert = nc.analytic_bounds(refs, tol)
        self.assertEqual(Fraction(cert["single_only_n2"]), Fraction(999, 3608) ** 2)
        self.assertGreater(Fraction(cert["single_only_n2"]), refs["moving"][2] + tol)
        self.assertEqual(len(cert["comparison"]), 8)
        for row in cert["comparison"]:
            n = row["N"]
            losses = [
                Fraction(cert["active_loss_lower"][str(mask.bit_count())])
                for mask in range(1, 2**n)
            ]
            lower = sum(losses) / 2**n
            self.assertEqual(str(lower), row["lower_fraction"])
            self.assertTrue(row["excluded"])
            self.assertGreater(lower, refs[row["curve"]][n] + tol)
            self.assertLess(
                lower, grid.common_loss(1, 0.1, 1.7, static=row["curve"] == "static")[n]
            )

    def test_inputs_tolerance_and_k6_regression(self):
        refs, tol = grid.load_references()
        self.assertEqual(refs["moving"][2], 0.07515358361774743)
        self.assertEqual(tol, 0.00022184300341296929)
        src = nc.load_quadrature_source()
        self.assertAlmostEqual(
            src["models"]["printed"]["value"]["2"], 0.14133787483032717, places=15
        )
        self.assertAlmostEqual(
            src["models"]["half"]["value"]["2"], 0.07561703286427907, places=15
        )

    def test_small_evaluate_formula(self):
        k, dt = 16, 0.2
        res = nc.evaluate(k=k, dt=dt, coarse_dt=None, models=(("printed", 1.0),))
        fine = res["models"]["printed"]["steps"]["fine"]
        c = 8.0 * math.sqrt(2.0)
        self.assertAlmostEqual(
            fine["n2_lower"],
            0.5 * (fine["grid_min_single_lower"] - c * math.pi / k),
            places=15,
        )
        self.assertFalse(fine["excluded"])
        self.assertIn("16", res["models"]["printed"]["n2_lower_by_grid"])

    def test_main_metrics_regression(self):
        self.assertTrue(METRICS.exists())
        data = json.loads(METRICS.read_text(encoding="utf-8"))
        self.assertEqual(data["selection"]["K"], 1024)
        self.assertEqual(data["selection"]["dt"], 0.1)
        self.assertTrue(data["selected_excluded"])
        main = data["models"]["printed"]["steps"]["fine"]
        self.assertTrue(main["excluded"])
        self.assertGreater(main["n2_lower"], main["gap_to_upper"] + 0.075)
        self.assertGreater(main["n2_lower"], data["paper_upper_n2"])
        self.assertLess(
            data["models"]["printed"]["step_halving"]["max_single_loss_change"], 1e-6
        )
        self.assertFalse(data["models"]["half"]["steps"]["fine"]["excluded"])
        csv_path = METRICS.with_name("comparison.csv")
        self.assertNotIn(b"\r", csv_path.read_bytes())


if __name__ == "__main__":
    unittest.main()
