"""Finite-sum cross-check for the two-Pauli peak. No quadrature or entropy series."""
import math
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fern_two_pauli import figure_vertices

try:
    import numpy as np
except ImportError:
    np = None


def residual(p, n=74):
    # For a given weight w of the lighter bit pattern the two possibilities
    # have w and 5-w flips. Split their joint masses by the phase parity.
    def masses(w, k):
        a, b = (1-p)**(5-k), (1-3*p)**(5-k)
        return math.comb(5, w)*p**k * np.array([a+b, a-b]) / 2

    def factors(w):
        left, right = masses(w, w), masses(w, 5-w)
        a = left + right
        r = (left - right) / a
        return [(np.array([math.comb(m, j) for j in range(m+1)], dtype=float)
                 * a[0]**np.arange(m+1) * a[1]**np.arange(m, -1, -1),
                 r[0]**np.arange(m+1) * r[1]**np.arange(m, -1, -1)) for m in range(n+1)]

    parts = [factors(w) for w in range(3)]
    terms = []
    total = 0
    for i in range(n+1):
        a, u = parts[0][i]
        for j in range(n-i+1):
            b, v = parts[1][j]
            c, w = parts[2][n-i-j]
            prob = (a[:, None, None] * b[None, :, None] * c[None, None, :])
            bias = (u[:, None, None] * v[None, :, None] * w[None, None, :])
            # Complement all three phase counts to obtain the paired branch.
            h_phase = np.log1p(prob[::-1, ::-1, ::-1] / prob)
            # 0 log(0) = 0 when the parity is certain.
            neg = np.maximum(1-bias, 1e-300)
            info = ((1+bias)*np.log1p(bias) + neg*np.log(neg))/2
            multiplicity = math.comb(n, i)*math.comb(n-i, j)
            terms.append(float(multiplicity) * np.sum(prob * (h_phase-info)))
            total += prob.size
    assert total == math.comb(n+5, 5)
    return math.fsum(terms) / math.log(2)


@unittest.skipIf(np is None, "install NumPy for the independent finite sum")
class TwoPauliPeak(unittest.TestCase):
    def test_figure_and_table(self):
        # 50 supplied integer positions, excluding the clipped n2~50.67.
        v2 = (
            552, 928, 1280, 1611, 1919, 2207, 2475, 2723, 2952, 3163,
            3356, 3531, 3690, 3834, 3961, 4074, 4172, 4256, 4326, 4384,
            4429, 4461, 4482, 4491, 4489, 4477, 4454, 4421, 4379, 4327,
            4266, 4197, 4120, 4034, 3940, 3839, 3731, 3615, 3493, 3365,
            3230, 3089, 2942, 2789, 2631, 2468, 2299, 2126, 1948, 1765,
        )
        v3 = [y for _, y in figure_vertices()]
        for values in (v2, v3):
            self.assertEqual(len(values), 50)
            self.assertEqual(values.index(max(values)) + 51, 74)
        scale = 0.00004 / 4452
        drift = max(abs((a-420)*scale - (b-800)*1e-8) for a, b in zip(v2, v3))
        self.assertLess(drift, (scale + 1e-8)/2)
        for peak in (0.113905 + (4491-420)*scale, 0.11394158):
            self.assertLess(residual(peak), -4e-6)
        self.assertLess(residual(0.11394252135), -2e-10)
        self.assertGreater(residual(0.11394252145), 1e-10)
