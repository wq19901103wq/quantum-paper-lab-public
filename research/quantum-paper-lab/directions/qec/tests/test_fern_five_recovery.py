"""Independent checks on the five-qubit Unoptimized cell of Fern Table IV."""
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from fern_unoptimized import channel_map, five_u


def logical_patterns():
    """Classify Pauli strings by their residual logical error after recovery."""
    generators = ['XZZXI'[i:] + 'XZZXI'[:i] for i in range(4)]

    def anticommutes(a, b):
        return sum(x != y and 'I' not in (x, y) for x, y in zip(a, b)) % 2

    def labels(error):
        syndrome = tuple(anticommutes(error, g) for g in generators)
        # In IXZY order, the low bit is logical X and the high bit logical Z.
        return syndrome, anticommutes(error, 'ZZZZZ') + 2*anticommutes(error, 'XXXXX')

    errors = list(product('IXZY', repeat=5))
    recovery = dict(labels(e) for e in errors if e.count('I') >= 4)
    if len(recovery) != 16:
        raise ValueError('not all syndromes have unique single-error recovery')
    patterns = [Counter() for _ in range(4)]
    for e in errors:
        syndrome, logical = labels(e)
        counts = tuple(e.count(letter) for letter in 'IXZY')
        patterns[logical ^ recovery[syndrome]][counts] += 1
    return patterns


def axes(weights, total):
    i, x, z, y = weights
    return tuple(Fraction(2*(i+a), total)-1 for a in (x, y, z))


def interval_image(box):
    """Enclose U by monotonicity in y,z and concavity in x on the unit cube."""
    def bound(x, y, z):
        if not all(0 <= a <= b <= 1 for a, b in (x, y, z)):
            raise ValueError('box outside unit cube')
        lo = min(five_u(t, y[0], z[0]) for t in x)
        a, b, c = x[0], y[1], z[1]
        slope = 5*(b*b+c*c-b*b*c*c-a**4)/4
        hi = five_u(a, b, c) + max(0, slope)*(x[1]-a)
        # Round outwards to limit denominator growth.
        unit = 10**30
        return Fraction(lo*unit // 1, unit), Fraction(-((-hi*unit)//1), unit)
    return [bound(*(box[i:]+box[:i])) for i in range(3)]


def lower_bound():
    # Printed percent +/- half a last digit, converted to probabilities.
    low = Fraction(7147800245, 10**11)
    width = Fraction(1, 10**10 * 128)
    smallest = Fraction(1)
    for j in range(128):
        p = low + j*width
        q = (1-2*(p+width), 1-2*p)
        box = [q, tuple(t*t for t in q), q]
        for _ in range(4):
            box = interval_image(box)
        smallest = min(smallest, *(pair[0] for pair in box))
    return smallest


class FiveQubitRecoveryTest(unittest.TestCase):
    def test_recovery_on_degree_five_simplex(self):
        patterns = logical_patterns()
        self.assertEqual([sum(v.values()) for v in patterns], [256]*4)
        nodes = 0
        for weights in product(range(6), repeat=4):
            if sum(weights) != 5:
                continue
            nodes += 1
            def mass(exponents):
                i, x, z, y = weights
                a, b, c, d = exponents
                return i**a * x**b * z**c * y**d
            totals = [sum(n*mass(e) for e, n in v.items()) for v in patterns]
            self.assertEqual(sum(totals), 5**5)
            self.assertEqual(axes(totals, 5**5), channel_map('five', axes(weights, 5)))
        self.assertEqual(nodes, 56)

    def test_entire_rounding_interval_is_in_identity_basin(self):
        m = lower_bound()
        self.assertGreater(m, 0)
        self.assertGreater(3*m*m, 2)
        self.assertGreater(min(five_u(m, m, m), five_u(1, m, m)), m)
