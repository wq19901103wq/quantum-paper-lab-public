import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from browne_limit import critical_input, log_amplitudes, sample


class BrowneLimitTest(unittest.TestCase):
    def test_paper_recurrence(self):
        for a in (1.0, critical_input()[1], 8.0):
            with self.subTest(a=a):
                coefficients = [1.0, 0.0, a]
                for rounds in range(1, 6):
                    coefficients = [
                        math.fsum(
                            math.comb(n, k) * coefficients[k] * coefficients[n - k]
                            for k in range(max(0, n - len(coefficients) + 1),
                                           min(n + 1, len(coefficients)))
                        ) / 2**n
                        for n in range(2 * len(coefficients) - 1)
                    ]
                    for expected, log_value in zip(coefficients[::2], log_amplitudes(a, 2**rounds),
                                                   strict=True):
                        self.assertTrue(math.isclose(expected, math.exp(log_value), rel_tol=1e-12))

    def test_fixed_cutoff_hides_tail(self):
        _, critical = critical_input()
        below = sample(0.95 * critical, 11)["log10_vacuum_fidelity"]
        above = sample(1.05 * critical, 11)["log10_vacuum_fidelity"]
        self.assertGreater(below["full"], -1e-5)
        self.assertGreater(above["cut40"], -1e-5)
        self.assertLess(above["full"], -10)

    def test_critical_norm_growth(self):
        _, critical = critical_input()
        earlier = sample(critical, 13)["log10_vacuum_fidelity"]["full"]
        later = sample(critical, 15)["log10_vacuum_fidelity"]["full"]
        self.assertAlmostEqual(10**(earlier - later), 2, delta=0.02)
