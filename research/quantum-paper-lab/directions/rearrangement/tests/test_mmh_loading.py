"""Small exhaustive checks independent of the large-system inversion."""

import importlib.util
import itertools
import unittest
from fractions import Fraction
from math import comb
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "scripts/mmh_loading.py"
SPEC = importlib.util.spec_from_file_location("loading", PATH)
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class LoadingTests(unittest.TestCase):
    def test_binomial_exact(self):
        for n in range(9):
            for k in range(n + 2):
                for a in range(5):
                    num, den = m.binomial_tail(n, k, a, 4)
                    expected = sum(
                        Fraction(comb(n, j) * a**j * (4 - a) ** (n - j), 4**n)
                        for j in range(k, n + 1)
                    )
                    self.assertEqual(Fraction(num, den), expected)

    def test_conditional_and_monotonic(self):
        # Exhaust all occupancy subsets, including rejected samples.
        previous = Fraction(0)
        for a in range(1, 8):
            p = Fraction(a, 8)
            accepted = event = Fraction(0)
            for bits in itertools.product((0, 1), repeat=9):
                weight = p ** sum(bits) * (1 - p) ** (9 - sum(bits))
                if sum(bits) >= 4:
                    accepted += weight
                    if sum(bits[:6]) >= 4:
                        event += weight
            exact = event / accepted
            en, ed = m.binomial_tail(6, 4, a, 8)
            an, ad = m.binomial_tail(9, 4, a, 8)
            self.assertEqual(exact, Fraction(en * ad, ed * an))
            self.assertGreaterEqual(exact, previous)
            # Production conditional implementation, with 3x3 -> 2x2.
            cdf = m.conditional_cdf(3, 2, [6, 9], a * 1250)
            self.assertGreaterEqual(Fraction(cdf[0], m.SCALE), exact)
            self.assertLess(Fraction(cdf[0], m.SCALE) - exact, Fraction(1, m.SCALE))
            previous = exact
        limit = m.conditional_cdf(3, 2, [6, 9], 0)[0]
        self.assertGreaterEqual(
            Fraction(limit, m.SCALE), Fraction(comb(6, 4), comb(9, 4))
        )

    def test_geometry(self):
        for w, h, _, _ in m.PAPER:
            ns = m.neighborhoods(w, h)
            self.assertEqual(ns[0], h * h)
            self.assertEqual(ns, sorted(ns))
            self.assertLessEqual(ns[-1], w * w)
        self.assertEqual(m.neighborhoods(20, 15)[4], 349)

    def test_rounding_and_convolution(self):
        self.assertEqual(m.budgets("8.10", "16.8"), (162, 336))
        self.assertEqual(m.budgets("7.60", "15.7"), (152, 314))
        for q in range(26):
            t = m.frames(q)
            self.assertGreaterEqual(t * t, 64 * q)
            if t:
                self.assertLess((t - 1) ** 2, 64 * q)
            d = m.isqrt(16 * q)
            self.assertLessEqual(d * d, 16 * q)
        pmf = {0: m.SCALE // 2, 2: m.SCALE // 2}
        num, den = m.convolution(pmf, 2, trials=3)
        self.assertEqual(Fraction(num, den), Fraction(1, 2))
        self.assertEqual(
            sum(m.distribution([0, m.SCALE // 2, m.SCALE], lambda q: q).values()),
            m.SCALE,
        )


if __name__ == "__main__":
    unittest.main()
