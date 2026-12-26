from pathlib import Path
import sys
import unittest

import numpy as np
import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verstraete_jordan as vs


class JordanTests(unittest.TestCase):
    def test_same_spectrum_different_chains(self):
        rows = vs.jordan()
        self.assertEqual([r["family"] for r in rows if not r["match"]], ["L_ab3"])
        self.assertEqual(rows[3]["observed"].replace("2,1", "3"), rows[-1]["observed"])
        self.assertIn("4/5: 2,1", rows[3]["observed"])
        self.assertIn("4/5: 3", rows[-1]["observed"])

    def test_all_reductions_and_maps(self):
        rows = vs.reduced_examples()
        self.assertEqual(len(rows), 40)
        self.assertLess(max(abs(r["error"]) for r in rows), 1e-10)
        self.assertEqual(sum(r["computed"] > 0 for r in rows if r["metric"] == "roof"), 8)
        self.assertEqual(len(vs.maps()), 9)
        self.assertLess(max(r["error"] for r in vs.maps()), 1e-10)

    def test_hyperdeterminant(self):
        rng = np.random.default_rng(30)
        for _ in range(12):
            col = rng.standard_normal(8) + 1j * rng.standard_normal(8)
            col /= np.linalg.norm(col)
            self.assertAlmostEqual(4 * abs(vs.discriminant(col)), vs.three_tangle_pure(col), places=12)

    def test_g_quartic_symbolically(self):
        a, b, c, d, t = sp.symbols("a b c d t")
        u, v = (a + d) / 2, (a - d) / 2
        w, z = (b + c) / 2, (b - c) / 2
        q = 8 * a * a * d * d + 8 * b * b * c * c - 4 * (a * a + d * d) * (b * b + c * c)
        r = (a * a - d * d) * (b * b - c * c)
        delta = vs.discriminant([u, t * z, t * w, v, t * v, w, z, t * u])
        self.assertEqual(sp.expand(8 * delta - 2 * r * (1 + t**4) - q * t**2), 0)

    def test_scaling_and_printed_beta(self):
        rows = vs.generic()
        for row in rows:
            self.assertLess(row["isometry"], 1e-10)
            self.assertLess(row["reconstruction"], 1e-10)
            if row["method"] == "printed":
                self.assertGreater(row["max_tangle"], 0.04)
            else:
                self.assertLess(row["max_tangle"], 1e-10)
                self.assertLess(row["average_60d"], 1e-10)
        self.assertAlmostEqual(rows[1]["beta_real"], rows[17]["beta_real"])
        self.assertGreater(abs(rows[0]["beta_real"] - rows[16]["beta_real"]), 3.0)

    def test_normalization_and_phase(self):
        rows, checks = vs.filters()
        self.assertGreater(checks["smallest_input_eigenvalue"], 0)
        for key in (
            "power_sum_error",
            "scaled_error",
            "applied_error",
            "determinant_error",
            "step_det_error",
        ):
            self.assertLess(checks[key], 1e-10)
        self.assertLess(checks["marginal"], 1e-8)
        for a in (2, 4):
            self.assertLess(np.ptp([r[f"M{a}_before"] for r in rows]), 1e-10)
            self.assertGreater(rows[0][f"M{a}_after"], rows[0][f"M{a}_before"])
        self.assertGreater(abs(rows[0]["M1_before"] - rows[6]["M1_before"]), 0.6)
