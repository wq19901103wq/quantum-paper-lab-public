import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qnd_pair as p


class PairTests(unittest.TestCase):
    def test_physical_polynomial(self):
        for pair in (p.filters(2), (1.3, -0.7, 0.4, 1.2), (0.2, 0.8, 2.0, 0.5)):
            a, b, c, e = p.coefficients(pair)
            for x in (0.2, 0.6, 1.0, 2.0, 7.0):
                rho = p.rotation(x, pair)
                t = x * x
                self.assertAlmostEqual(
                    (t * t + a * t + b) * math.sin(rho),
                    (c * t + e) * math.cos(rho),
                    places=10,
                )

    def test_paper_angle(self):
        pair = p.filters(2)
        for x in (0.1, 0.5, 1.0, 3.0, 10.0):
            lam = -math.pi / 2 + p.rotation(x, pair)
            self.assertAlmostEqual(
                math.sin(lam + math.atan(x * x * (1 + x * x) / 2)), 0, places=13
            )

    def test_exact_linear_solver(self):
        # x <= 0 and x >= 1, with four unrestricted variables.
        A, b = p.constraints([p.Q(1)], [(p.Q(0), p.Q(1))], [1])
        self.assertEqual(p.phase_one(A, b)[0], 0)
        A = [[1, 0, 0, 0, -1, 0, 0, 0], [-1, 0, 0, 0, 1, 0, 0, 0]]
        self.assertLess(p.phase_one(A, [0, -1])[0], 0)
        self.assertEqual(p.phase_one(A, [2, -1])[0], 0)

    def test_complete_exclusion(self):
        metrics, records = p.build()
        cert = metrics["arbitrary_pair"]
        self.assertTrue(cert["excluded"])
        self.assertTrue(cert["dual_checked"])
        self.assertEqual(cert["cases"], 2048)
        self.assertEqual(len(records), 117)
        self.assertEqual(metrics["paper_frequency_dependent_input"]["pass_3pct"], 10)
        self.assertEqual(metrics["fixed_minus_pi_over_four_same_pair"]["pass_3pct"], 0)
        self.assertFalse(metrics["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
