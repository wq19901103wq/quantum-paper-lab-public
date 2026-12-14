"""独立以原文式 45、A2、A4、A6 对照传播与优化。"""

import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from domains_gain import fidelity, mean_fidelity, optimize


def reference(r, eta, lam, g):
    sm = 1-eta+eta*math.exp(-2*r)
    sp = 1-eta+eta*math.exp(2*r)
    q = 1+g*g+sm*(g+1)**2/2+sp*(g-1)**2/2
    return 2*lam/(lam*q+2*(1-g)**2)


class DomainsGainTests(unittest.TestCase):
    def test_equations_and_extrema(self):
        for eta in (0.0, 0.5, 0.7, 0.9, 0.99, 1.0):
            for i in range(101):
                r = i/20.0
                sm = 1-eta+eta*math.exp(-2*r)
                sp = 1-eta+eta*math.exp(2*r)
                self.assertAlmostEqual(fidelity(r, eta), 1/(1+sm), delta=1e-11)
                for lam in (0.001, 2.0):
                    expected = (1+lam*(sp-sm)/4)/(1+lam*(2+sp+sm)/4)
                    g, value = optimize(r, eta, lam)
                    with self.subTest(r=r, eta=eta, lam=lam):
                        self.assertAlmostEqual(g, expected, delta=1e-7)
                        self.assertAlmostEqual(value, reference(r, eta, lam, expected), delta=1e-11)
                        self.assertAlmostEqual(mean_fidelity(r, eta, lam, 1.0), fidelity(r, eta), delta=1e-11)
                        for trial in (-2.0, 0.0, 0.5, 1.0, 2.0, g-1e-4, g+1e-4):
                            actual = mean_fidelity(r, eta, lam, trial)
                            self.assertAlmostEqual(actual, reference(r, eta, lam, trial), delta=1e-11)
                            self.assertGreaterEqual(value+1e-14, actual)

    def test_classical_boundaries(self):
        for lam in (0.001, 0.1, 2.0, 10.0):
            for eta in (0.0, 0.5, 0.7, 0.9, 0.99, 1.0):
                g, value = optimize(0.0, eta, lam)
                self.assertAlmostEqual(g, 1/(1+lam), delta=1e-7)
                self.assertAlmostEqual(value, (1+lam)/(2+lam), delta=1e-11)
            self.assertAlmostEqual(optimize(5.0, 0.0, lam)[1], (1+lam)/(2+lam), delta=1e-11)
        self.assertEqual(fidelity(0.0, 1.0), 0.5)
        self.assertEqual(fidelity(5.0, 0.0), 0.5)

    def test_invalid_inputs(self):
        for r, eta in ((-0.1, .9), (5.1, .9), (0., -.1), (0., 1.1),
                       (math.nan, .9), (0., math.inf)):
            for function in (lambda: fidelity(r, eta),
                             lambda: mean_fidelity(r, eta, 2., 1.),
                             lambda: optimize(r, eta, 2.)):
                with self.assertRaises(ValueError):
                    function()
        for lam in (0., -1., math.inf, math.nan):
            with self.assertRaises(ValueError):
                optimize(1., .9, lam)
            with self.assertRaises(ValueError):
                mean_fidelity(1., .9, lam, 1.)
        for g in (math.inf, -math.inf, math.nan):
            with self.assertRaises(ValueError):
                mean_fidelity(1., .9, 2., g)


if __name__ == '__main__':
    unittest.main()
