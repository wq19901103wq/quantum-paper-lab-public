import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import robust_area as r


class AreaTests(unittest.TestCase):
    def test_constant_drive(self):
        curves = {
            (1, "A"): ([-0.5, 0.5], [0.25, 0.25]),
            (1, "phase"): ([-0.5, 0.5], [0.0, 0.0]),
        }
        q, _ = r.propagate(curves, 1, [0.0], 32)[0]
        self.assertAlmostEqual(q[0], math.cos(math.pi / 4), places=13)
        self.assertAlmostEqual(q[1], math.sin(math.pi / 4), places=13)

    def test_area_saturation(self):
        # Target identity, change constant positive drive: L1=2theta.
        e = 1 - math.cos(0.2)
        geo, op = r.lower_bounds(e, [(-300.0, -300.0)])
        self.assertAlmostEqual(geo, 0.4, places=13)
        self.assertLessEqual(op, geo)

    def test_inside_bound(self):
        self.assertEqual(r.lower_bounds(1e-5, [(-6.0, -4.0)]), (0.0, 0.0))

    def test_constant_and_impossible(self):
        self.assertEqual(r.allowed(0.9, 0, 0, [(-1.0, -1.0)]), [[0.0, r.TAU]])
        self.assertEqual(r.allowed(0, 0, 0, [(-6.0, -5.0)]), [])

    def test_split_bands(self):
        strokes = [(-2.0, -1.9), (-4.0, -3.9)]
        rs = r.allowed(0.0, 1.0, 0.0, strokes)
        self.assertEqual(len(rs), 4)
        for beta in (0.01, 0.015, 0.1, 0.145, 0.2):
            e = 1 - math.cos(beta)
            self.assertEqual(r.contains(beta, rs), r.contains(math.log10(e), strokes))

    def test_wrap_endpoints(self):
        rs = r.allowed(0.5, 0.5, 0.0, [(-300.0, -1.0)])
        self.assertTrue(r.contains(0.0, rs))
        self.assertTrue(r.contains(r.TAU, rs))

    def test_decimal_extremum(self):
        rs = r.allowed(0.9, 0.1, 0.0, [(-300.0, -1.0)])
        self.assertTrue(r.contains(0.0, rs))
        self.assertTrue(r.contains(r.TAU, rs))

    def test_maximum_closed_endpoint(self):
        s = r.phase_summary([[[0.0, 1.0]], [[1.0, 2.0]], [[3.0, 4.0]]])
        self.assertEqual(s["max_hits"], 2)
        self.assertEqual(s["beta"], 1.0)
        self.assertEqual(s["intersection"], [])

    def test_drive_vs_global_phase(self):
        q = (0.8, 0.6, 0.0, 0.0)
        self.assertAlmostEqual(r.error(q, 0), 0.2)
        self.assertAlmostEqual(r.error(tuple(-x for x in q), 0), 1.8)
        # Drive rotation leaves c0 fixed; at k=0 every beta has same F.
        self.assertEqual(r.allowed(0.8, 0.0, 0.0, [(-0.8, -0.6)]), [[0.0, r.TAU]])

    def test_conjugation_sign(self):
        beta = 0.31
        q = (0.8, 0.3, 0.4, math.sqrt(0.11))
        k = 5
        rotated = (
            q[0],
            q[1] * math.cos(beta) - q[2] * math.sin(beta),
            q[1] * math.sin(beta) + q[2] * math.cos(beta),
            q[3],
        )
        f = q[0] * math.sqrt(0.5) + math.sqrt(0.5) * (
            q[1] * math.cos(beta) - q[2] * math.sin(beta)
        )
        self.assertAlmostEqual(r.error(rotated, k), 1 - f)


if __name__ == "__main__":
    unittest.main()
