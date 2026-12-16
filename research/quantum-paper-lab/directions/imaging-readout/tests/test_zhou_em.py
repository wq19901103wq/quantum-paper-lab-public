"""Independent identities, boundary and complete author-data regression."""

import importlib.util
import math
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "zhou_em", Path(__file__).resolve().parents[1] / "scripts/zhou_em.py"
)
em = importlib.util.module_from_spec(spec)
spec.loader.exec_module(em)


class ZhouTests(unittest.TestCase):
    def test_distribution(self):
        # alpha=1 is geometric; verify both normalization and stated moments.
        a, b = 2.5, 0.8
        p = [math.exp(em.logpmf(n, a, b)) for n in range(300)]
        mean = sum(n * v for n, v in enumerate(p))
        self.assertAlmostEqual(sum(p), 1)
        self.assertAlmostEqual(mean, a / b)
        self.assertAlmostEqual(
            sum((n - mean) ** 2 * v for n, v in enumerate(p)), a * (1 + b) / b**2
        )
        self.assertAlmostEqual(math.exp(em.logpmf(3, 1, 1)), 1 / 16)

    def test_posterior_identity_and_product(self):
        grid = [0.1, 0.4, 0.7, 0.9]
        p, mean = em.posterior([0, 2], grid, (1, 1), (1, 1))
        self.assertEqual(p, [0.25] * 4)
        self.assertAlmostEqual(mean, 0.525)
        p, _ = em.posterior([0, 2], grid, (1, 1), (2, 1))
        direct = [(1 - x) * 0.5 + x * 0.25 for x in grid]
        direct = [v * ((1 - x) / 8 + x * 3 / 16) for v, x in zip(direct, grid)]
        self.assertTrue(
            all(abs(v - w / sum(direct)) < 1e-14 for v, w in zip(p, direct))
        )

    def test_boundary(self):
        params, info = em.update([2, 2], 0.5, (1, 1), (3, 2))
        self.assertEqual(params, (4, 2))
        self.assertTrue(info["variance_le_mean"])

    def test_fidelity_and_slope(self):
        self.assertAlmostEqual(em.fidelity(0.2, 0.2), 1)
        self.assertEqual(em.fidelity(0, 1), 0)
        self.assertAlmostEqual(em.slope([1, 2, 3], [9, 11, 13]), 2)

    def test_complete_author_trajectory(self):
        result, _ = em.calculate()
        self.assertEqual(result["samples"]["state"], 196)
        self.assertEqual(result["samples"]["dark"], 500)
        self.assertEqual(len(result["trajectory"]), 11)
        for row in result["trajectory"]:
            self.assertLess(row["free"]["tv"], 1e-7)
            self.assertLess(row["replay"]["tv"], 1e-7)
            self.assertLess(abs(row["alpha_delta"]), 2e-8)
            self.assertLess(abs(row["beta_delta"]), 3e-9)
        for tau, printed in (("25ms", 99.78), ("12.5ms", 99.14), ("6ms", 98.87)):
            by_time = result["fidelity"][tau]
            self.assertEqual(by_time["caption"]["n"], 6)
            self.assertEqual(round(by_time["caption"]["mean"] * 100, 2), printed)
            for label in ["all8", "first7"]:
                self.assertNotEqual(round(by_time[label]["mean"] * 100, 2), printed)
        self.assertAlmostEqual(
            result["timing"]["slope_ratio"], 100.5571961564, places=8
        )


if __name__ == "__main__":
    unittest.main()
