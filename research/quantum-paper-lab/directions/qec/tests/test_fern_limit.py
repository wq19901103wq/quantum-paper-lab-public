import math, sys, unittest
from pathlib import Path
from fractions import Fraction as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_limit as f


class LongCode(unittest.TestCase):
    def test_small_entropies(self):
        for c in range(3):
            for p in (0.05, 0.08, 0.11, 0.14):
                q, a, b = f.factors(p, c)
                for n in range(1, 10):
                    delta = f.scaled_x(n, q) * b ** (n / 2) - f.scaled_z(n, p, c) * a**n
                    self.assertAlmostEqual(
                        delta,
                        f.fw.average_conditional_entropy(n, c, p) - 1,
                        delta=1e-12,
                    )

    def test_central(self):
        for n in (1, 2, 127, 128, 1999, 2000, 2001, 16384):
            self.assertAlmostEqual(
                f.central(n), math.comb(n, n // 2) / 2**n, delta=1e-15
            )

    def test_limit_and_signs(self):
        for c in range(3):
            self.assertAlmostEqual(f.root(0, c), f.fw.prop3_threshold(c), delta=1e-12)
            self.assertEqual(
                abs(f.root(0, c) - float(f.PRINTED[c])) <= f.fw.TOLERANCE, c == 0
            )
            cert = f.certificate(c)
            for side in ["d_left_upper", "d_right_lower"]:
                self.assertIn("/", cert[side])
            for n in (cert["min_n"], 20 * 10**9, 20 * 10**9 + 1, cert["max_n"]):
                lo, hi = [
                    float(F(f.PRINTED[c]) / 100 + sign * f.HALF) for sign in (-1, 1)
                ]
                self.assertLess(f.log_ratio(n, lo, c), 0)
                self.assertGreater(f.log_ratio(n, hi, c), 0)
                self.assertLess(abs(f.root(n, c) - float(f.PRINTED[c])), f.fw.TOLERANCE)

    def test_reversal(self):
        for c in range(3):
            p = f.root(0, c) / 100 + 0.0001
            self.assertLess(f.log_ratio(1024, p, c), 0)
            self.assertGreater(f.log_ratio(65536, p, c), 0)


if __name__ == "__main__":
    unittest.main()
