"""Cross-check the numerical claims connecting Figs. 3-6 and Table I."""
from fractions import Fraction
import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import rahn


def uncorrectable_pairs(n):
    """Weight-two Pauli patterns, following the recovery rules on pp. 10-11."""
    failures = 0
    for i, j in itertools.combinations(range(n), 2):
        for a, b in itertools.product('XYZ', repeat=2):
            if n == 9:
                # Each triplet corrects one bit flip. A pair of phase
                # flips cancels only when both hit the same triplet.
                same = i//3 == j//3
                failed = ((same and a in 'XY' and b in 'XY')
                          or (not same and a in 'YZ' and b in 'YZ'))
            elif n == 7:
                failed = {a, b} != {'X', 'Z'}
            elif n == 5:
                failed = True
            else:
                raise ValueError(n)
            failures += failed
    return failures


class PaperTests(unittest.TestCase):
    def test_leading_coefficients(self):
        # Shor and Shor' exchange output axes but have identical recovery rules.
        for n, expected in ((9, 16), (7, Fraction(49, 3)), (5, 10)):
            self.assertEqual(Fraction(uncorrectable_pairs(n), 9), expected)

    def test_shor_fixed_points(self):
        for f, printed in ((rahn.shor_p, .9003), (rahn.shor_r, .7297)):
            self.assertLessEqual(abs(rahn.interior_fixed_point(f) - printed), .00005)

    def test_ordering_at_positive_times(self):
        for i in range(1, 1201):
            x = math.exp(-i/1000)
            zbit = 1.5*x - .5*x**3
            yshor = 1.5*zbit**2*x**3 - .5*x**9
            ysteane = (7*x**3 + 42*x**5 - 33*x**7)/16
            order = [rahn.shor_r(x), rahn.five_qubit_u(x), rahn.steane_s(x),
                     rahn.shor_p(x), ysteane, yshor]
            self.assertTrue(all(a > b for a, b in zip(order, order[1:])), i)
