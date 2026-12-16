"""Independent small distributions and archive regressions."""

import math
import sys
import unittest
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dejmps_pools as p


def forward(n, ps):
    dist = {n: F(1)}
    for prob in ps:
        nxt = {}
        for m, mass in dist.items():
            h = m // 2
            for j in range(h + 1):
                value = mass * math.comb(h, j) * prob**j * (1 - prob) ** (h - j)
                nxt[j] = nxt.get(j, F(0)) + value
        dist = nxt
    return sum(j * v for j, v in dist.items())


class PoolsTests(unittest.TestCase):
    def test_independent_rational(self):
        ps = [F(2, 3), F(3, 5), F(4, 7)]
        values = p.backward(list(map(float, ps)), 47)
        for n in range(48):
            self.assertAlmostEqual(values[n], float(forward(n, ps)), delta=1e-13)

    def test_rare_and_floor(self):
        ps = [0.51, 0.55, 0.59, 0.62, 0.66, 0.71, 0.8]
        values = p.backward(ps, 129)
        self.assertTrue(all(x == 0 for x in values[:128]))
        closed = math.prod(prob ** (128 // 2 ** (j + 1)) for j, prob in enumerate(ps))
        self.assertTrue(math.isclose(values[128], closed, rel_tol=1e-11))
        self.assertEqual(values[128], values[129])

    def test_perfect_and_endpoints(self):
        self.assertEqual(p.backward([1.0] * 10, 2051)[-1], 2.0)
        self.assertEqual(p.bin_expect([3.0, 7.0], 1, 0), 3.0)
        self.assertEqual(p.bin_expect([3.0, 7.0], 1, 1), 7.0)

    def test_five_all_integer_bounds(self):
        for a in p.STARTS:
            row = p.certify(a)
            self.assertLess(row["max_suffix_ratio"], 800)
            self.assertLess(row["tail_upper"], 800)
            self.assertEqual(row["checked"], row["finite_last"] - 127)

    def test_thinning_ancestors(self):
        d = [F(2, 3), F(3, 5), F(4, 7)]
        b = [F(3, 5), F(2, 3), F(1, 2)]
        cap = math.prod(
            max(F(1), x / y) ** (2 ** (2 - i)) for i, (x, y) in enumerate(zip(d, b))
        )
        for n in range(8, 25):
            self.assertLessEqual(forward(n, d), cap * forward(n, b))

    def test_rational_enclosures(self):
        # Independent normalized, exact probability recursion including endpoints.
        for a in (F(1, 2), F(501, 1000), F(51, 100), F(525, 1000), F(11, 20)):
            for twirl in (True, False):
                A, B, C, D = a, *[(1 - a) / 3] * 3
                lo = int(a * 10000)
                for lower, upper in p.round_bounds(lo, lo + 1, 10000, twirl):
                    prob = (A + B) ** 2 + (C + D) ** 2
                    self.assertLessEqual(lower, prob * p.UNIT)
                    self.assertLessEqual(prob * p.UNIT, upper)
                    A, B, C, D = (
                        (A * A + B * B) / prob,
                        2 * C * D / prob,
                        (C * C + D * D) / prob,
                        2 * A * B / prob,
                    )
                    if twirl:
                        B = C = D = (1 - A) / 3

    def test_entire_interval(self):
        proof = p.continuous()
        self.assertEqual(proof["unresolved_numerators"], [])
        self.assertEqual(proof["cells"], 80)
        self.assertEqual(proof["upper_milli"], 793425)
        self.assertLess(proof["largest_cap_numerator"], 800 * p.UNIT)

    def test_old_and_paper(self):
        self.assertEqual(len(p.regression()["far_boundary"]), 4)
        self.assertLess(p.figure_check({})["max_abs_diff_fig2"], 1 / 147)


if __name__ == "__main__":
    unittest.main()
