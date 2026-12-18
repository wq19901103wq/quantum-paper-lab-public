import importlib.util
import unittest
from fractions import Fraction as F
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "bias", Path(__file__).parents[1] / "scripts/duan_polarization_bias.py"
)
bias = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bias)


class PolarizationBiasTests(unittest.TestCase):
    def test_uniform_matches_occupancy_examples(self):
        self.assertEqual(
            bias.p(10, 50, F(7, 10), F(1, 2)),
            F(7, 10) ** 10
            * math_factorial(10)
            * (bias.c(100, 10) - 2 * bias.c(50, 10))
            / 100**10,
        )
        self.assertEqual(bias.p(5, 10, F(1, 5), F(1, 2)), F(9, 50000))

    def test_symmetry_and_global_maximum(self):
        for n, m, e in [(10, 50, F(7, 10)), (5, 10, F(1, 5))]:
            self.assertEqual(bias.p(n, m, e, F(1, 4)), bias.p(n, m, e, F(3, 4)))
            self.assertLess(bias.p(n, m, e, F(1, 4)), bias.p(n, m, e, F(1, 2)))

    def test_bernstein_expansion(self):
        import math

        for case in bias.CASES:
            n, m, e = case[:3]
            b = list(map(F, bias.analyze(*case)["p_bernstein_coefficients"]))
            self.assertEqual(b, b[::-1])
            self.assertTrue(all(b[k] < b[k + 1] for k in range(n // 2)))
            for t in (F(1, 10), F(1, 2), F(3, 4)):
                self.assertEqual(
                    sum(
                        math.comb(n, k) * a * t**k * (1 - t) ** (n - k)
                        for k, a in enumerate(b)
                    ),
                    bias.p(n, m, e, t),
                )

    def test_joint_intervals_and_endpoint_diagnostic(self):
        r, _ = bias.run()
        self.assertIsNotNone(r["cases"][0]["common_t_interval"])
        self.assertIsNone(r["cases"][1]["common_t_interval"])
        self.assertGreater(
            r["cases"][1]["inclusive_endpoints_p"], r["cases"][1]["uniform_p"]
        )


def math_factorial(n):
    import math

    return math.factorial(n)


if __name__ == "__main__":
    unittest.main()
