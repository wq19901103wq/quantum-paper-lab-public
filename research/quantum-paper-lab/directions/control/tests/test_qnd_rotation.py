"""Tests use independent covariance and affine identities, not a fit."""

import importlib.util
import math
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "rotation", Path(__file__).resolve().parents[1] / "scripts/qnd_rotation.py"
)
q = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(q)


class RotationTests(unittest.TestCase):
    def test_fixed_and_optimum(self):
        for x in (0.2, 0.4, 1.0, 1.4, 3.0, 10.0):
            k = q.coupling(x)
            w = (q.S * (k + 1) ** 2 + (k - 1) ** 2 / q.S) / (4 * k)
            self.assertAlmostEqual(
                q.amplitude(x, -math.pi / 4), math.sqrt(w) / x, places=11
            )
            self.assertAlmostEqual(
                q.amplitude(x, -math.atan(1 / k)),
                math.sqrt(q.S * (1 + k * k) / (2 * k)) / x,
                places=11,
            )

    def test_full_inverse(self):
        rows = q.load_source(q.ROOT / "results/qnd-source-20261216/source.csv")
        for r in rows:
            if r["curve"] != "fixed":
                continue
            arcs = q.allowed(r["x"], r["paper"])
            for j in range(721):
                angle = j * math.pi / 720
                error = abs(q.amplitude(r["x"], angle) / r["paper"] - 1)
                if abs(error - q.TOL) > 1e-10:
                    self.assertEqual(q.contains(arcs, angle), error <= q.TOL)
            for a, b in arcs:
                for angle in (a, b, (a + b) / 2):
                    self.assertLessEqual(
                        abs(q.amplitude(r["x"], angle) / r["paper"] - 1), q.TOL + 1e-11
                    )
        self.assertEqual(q.allowed(1.0, 1e-5), [])

    def test_circular_range(self):
        sets = [[(3.0, 3.1)], [(0.1, 0.2)]]
        result = q.minimum_range(sets)
        self.assertAlmostEqual(result["width_rad"], math.pi - 3.1 + 0.1)
        self.assertAlmostEqual(q.distance(*sets), result["width_rad"])
        self.assertEqual(q.distance([(0.0, 1.0)], [(0.5, 2.0)]), 0.0)

    def test_cavity_identity(self):
        for xi in (-2.0, -0.4, 0.4, 2.0):
            d = 0.7
            for x in (0.2, 0.5, 1.7, 4.0):
                rotation = math.atan(xi + x / d) + math.atan(xi - x / d)
                cot = 1 / math.tan(rotation)
                self.assertAlmostEqual(
                    cot, (1 - xi * xi + x * x / (d * d)) / (2 * xi), places=10
                )

    def test_results_and_certificate(self):
        m, rows = q.build()
        self.assertEqual(len(rows), 117)
        self.assertEqual(m["baselines"]["fixed"]["pass_3pct"], 16)
        self.assertEqual(m["baselines"]["si"]["pass_3pct"], 49)
        cert = m["single_lossless_cavity"]
        self.assertTrue(cert["excluded"])
        self.assertGreater(cert["margin"], 1.0)
        for lo, hi in cert["residual_intervals"]:
            self.assertTrue(lo > 0 or hi < 0)
        span = m["inversion"]["minimum_angle_range"]["width_rad"]
        self.assertAlmostEqual(span, 0.264648144093115, places=12)
        sets = [q.allowed(r[1], r[2]) for r in rows]
        # Any arc joining these two admissible sets must span at least their distance.
        pair_bound = max(q.distance(a, b) for a in sets for b in sets)
        self.assertAlmostEqual(span, pair_bound, places=12)
        for row in rows:
            self.assertLessEqual(abs(row[7] / row[2] - 1), q.TOL + 1e-10)
        self.assertFalse(m["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
