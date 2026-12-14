"""Run: python -m unittest discover -s directions/control/tests -p test_dense_baselines.py."""

import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from dense_baselines import coherent, squeezed, thermal


class DenseBaselinesTest(unittest.TestCase):
    def test_paper_grid(self):
        # Independent analytical references, never passed into the simulation.
        for index in range(201):
            n = index / 20
            with self.subTest(n=n):
                expected_thermal = ((1+n)*math.log1p(n) - n*math.log(n)
                                    if n else 0.0)
                self.assertLessEqual(abs(thermal(n)-expected_thermal), 1e-9)
                self.assertLessEqual(abs(coherent(n)-math.log1p(n)), 1e-9)
                capacity, r = squeezed(n)
                self.assertLessEqual(abs(capacity-math.log1p(2*n)), 1e-9)
                self.assertLessEqual(abs(r-0.5*math.log1p(2*n)), 1e-6)
                self.assertGreaterEqual(r, 0.0)
                self.assertLessEqual(r, math.asinh(math.sqrt(n)))
                self.assertLessEqual(math.sinh(r)**2, n+1e-14)

    def test_zero(self):
        self.assertEqual(thermal(0), 0.0)
        self.assertEqual(coherent(0), 0.0)
        self.assertEqual(squeezed(0), (0.0, 0.0))

    def test_thermal_truncation(self):
        # Sum a separate tail beyond the retained 512 photon-count outcomes.
        n = 10.0
        k = np.arange(512, 4096, dtype=float)
        log_p = -math.log1p(n) + k*math.log(n/(1+n))
        omitted = float(-np.dot(np.exp(log_p), log_p))
        exact_tail = (n/(1+n))**512 * (
            math.log1p(n)-(512+n)*math.log(n/(1+n)))
        self.assertLess(omitted, 3.4e-20)
        self.assertAlmostEqual(omitted/exact_tail, 1.0, places=12)

    def test_domain(self):
        for function in (thermal, coherent, squeezed):
            for n in (-0.01, 10.01, math.nan, math.inf, -math.inf):
                with self.subTest(function=function.__name__, n=n):
                    with self.assertRaises(ValueError):
                        function(n)


if __name__ == "__main__":
    unittest.main()
