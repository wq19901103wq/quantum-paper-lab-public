import sys, math
from fractions import Fraction as F
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_biased_tail as tail


class TailTests(unittest.TestCase):
    def test_central_complement_lower_bound(self):
        # Independently enumerate complementary binomial classes and confirm
        # that the selected central class is no larger than total HX.
        import smith_asymptotic as a

        for m in (9, 10, 15, 16):
            qx, qz = 0.31, 0.02
            w = m // 2
            gap = m - 2 * w
            mass = math.comb(m, w) * (
                qx**w * (1 - qx) ** (m - w) + qx ** (m - w) * (1 - qx) ** w
            )
            if m % 2 == 0:
                mass /= 2
            posterior = (qx / (1 - qx)) ** gap / (1 + (qx / (1 - qx)) ** gap)
            lower = mass * a.h2(posterior)
            v = (1 - 2 * qz) ** (2 * m)
            defect_upper = v / (2 * math.log(2) * (1 - v))
            self.assertAlmostEqual(
                float(tail.central_ratio(m, F(".31"), F(".02"))),
                lower / defect_upper,
                places=12,
            )
            self.assertLessEqual(lower, a.hx(m, qx) + 1e-14)

    def test_two_step_factor_formula(self):
        qx, qz = F(".366"), F(".01")
        for m in (400, 401, 511, 512):
            factor = tail.growth(m, qx, qz)
            self.assertGreater(factor, 1)
            self.assertGreater(
                tail.central_ratio(m + 2, qx, qz, 36),
                factor * tail.central_ratio(m, qx, qz, 36),
            )

    def test_signed_rate_against_short_code(self):
        import smith_biased_zero as base

        for m in (1, 2, 15, 16, 31):
            lo, hi = tail.signed_bounds(m, F(".31"), F(".02"))
            self.assertLess(lo, hi)
            expected = base.rate(0.02, m, 0.31) * math.log(2)
            self.assertAlmostEqual(float(lo), expected, places=13)
            self.assertAlmostEqual(float(hi), expected, places=13)
        lo, hi = tail.entropy_mass(1, 1)
        self.assertLess(lo, hi)
        self.assertAlmostEqual(lo / tail.SCALE, 2 * math.log(2), places=14)

    def test_finite_and_infinite_signs(self):
        data = tail.calculate()
        self.assertTrue(data["all_long_lengths_excluded"])
        self.assertEqual([c["champion_m"] for c in data["cases"]], [107, 217])


if __name__ == "__main__":
    unittest.main()
