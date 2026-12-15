"""Independent exhaustive checks of convolution and interpolated ranks."""

import itertools
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rlions_ranks as r


class RanksTests(unittest.TestCase):
    def test_integer_convolution_enumeration(self):
        for values in ([0, 2, 2], [1, 4], [3, 3]):
            origin, step, coeff, total = r.convolution(values)
            expected = {}
            for sample in itertools.product(values, repeat=len(values)):
                s = sum(sample)
                expected[s] = expected.get(s, 0) + 1
            self.assertEqual(total, len(values) ** len(values))
            self.assertEqual(
                {origin + i * step: c for i, c in enumerate(coeff) if c}, expected
            )

    def test_adjacent_ranks_exhaustive(self):
        # Includes ties, nonuniform probabilities and both interpolation weights.
        values = [0, 0, 1, 3]
        cdf = [0.5, 0.75, 0.75, 1.0]
        draws = 5
        for k in (1, 2, 4):
            for w in (0.025, 0.4, 0.975):
                quantiles = []
                for sample in itertools.product(values, repeat=draws):
                    a = sorted(sample)
                    quantiles.append((1 - w) * a[k - 1] + w * a[k])
                for t in (-0.1, 0.013, 0.41, 0.99, 1.01, 2.31, 3.1):
                    want = sum(x <= t for x in quantiles) / len(quantiles)
                    self.assertAlmostEqual(
                        r.rank_cdf(cdf, t, k, w, draws), want, places=12
                    )

    def test_binomial_independent_recurrence(self):
        n, p = 1000, 0.025
        mass = (1 - p) ** n
        masses = [mass]
        for j in range(n):
            mass *= (n - j) / (j + 1) * p / (1 - p)
            masses.append(mass)
        self.assertAlmostEqual(r.binomial_tail(n, p, 26), sum(masses[26:]), places=12)

    def test_interpolation_is_not_single_rank(self):
        # A Bernoulli endpoint interpolates to .5 when the two ranks differ.
        cdf = [0.5, 1.0]
        self.assertAlmostEqual(r.rank_cdf(cdf, 0.6, 1, 0.5, 2), 0.75)
        self.assertAlmostEqual(r.binomial_tail(2, 0.5, 2), 0.25)


if __name__ == "__main__":
    unittest.main()
