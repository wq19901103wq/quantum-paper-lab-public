"""Run: python3.11 -m unittest discover -s directions/control/tests -p test_broadband_swap.py."""

import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from broadband_swap import fidelity, optimum


class BroadbandSwapTests(unittest.TestCase):
    def test_closed_form_grid(self):
        # PRA 62 022309, equations (69)--(71), including Fig. 6 regime.
        for epsilon in (0, .01, .1, .3, .5, .7, .9, .99, .999999, 1):
            for omega in (0, 1e-8, .01, .1, .5, 1, 2, 10, -0.3):
                with self.subTest(epsilon=epsilon, omega=omega):
                    a = (1 + epsilon) ** 2 + omega ** 2
                    b = (1 - epsilon) ** 2 + omega ** 2
                    expected_g = (a*a - b*b) / (a*a + b*b)
                    expected_f = 1 / (1 + 2*a*b / (a*a + b*b))
                    gain, value = optimum(epsilon, omega)
                    self.assertLessEqual(abs(gain - expected_g), 1e-6)
                    self.assertLessEqual(abs(value - expected_f), 1e-9)
                    self.assertTrue(0 <= gain <= 1)

    def test_vacuum_and_threshold(self):
        gain, value = optimum(0, 0)
        self.assertEqual(gain, 0)
        self.assertAlmostEqual(value, .5, places=14)
        self.assertEqual(optimum(1, 0), (1, 1))
        for gain in (-1, 0, .9, 1.1):
            self.assertEqual(fidelity(1, 0, gain), 0)
        self.assertAlmostEqual(fidelity(0, 2, 1), 1/3)
        self.assertGreater(optimum(.999999, 0)[1], .999999)

    def test_amplitudes_and_nonoptimal_gains(self):
        for gain in (-2, 0, .4, 1, 2):
            epsilon, omega = .6, .2
            a = (1+epsilon)**2 + omega**2
            b = (1-epsilon)**2 + omega**2
            sp, sm = math.sqrt(a/b), math.sqrt(b/a)
            x = [(gain-1)*sp, -(gain+1)*sm,
                 -(gain-1)*sp, -(gain+1)*sm]
            p = [(gain+1)*sm, -(gain-1)*sp,
                 (gain+1)*sm, (gain-1)*sp]
            vx, vp = (sum(v*v/2 for v in values) for values in (x, p))
            expected = 1 / math.sqrt((1+vx/2)*(1+vp/2))
            self.assertAlmostEqual(fidelity(epsilon, omega, gain), expected, places=14)
            self.assertLessEqual(fidelity(epsilon, omega, gain), optimum(epsilon, omega)[1])

    def test_frequency_symmetry_and_extremes(self):
        for omega in (0, .1, 2, 1e308, 1e-300):
            self.assertEqual(optimum(.7, omega), optimum(.7, -omega))
            self.assertEqual(fidelity(.7, omega, .3), fidelity(.7, -omega, .3))
        self.assertEqual(optimum(1, 1e-300), (1, 1))
        gain, value = optimum(.5, 1e308)
        self.assertEqual(gain, 0)
        self.assertAlmostEqual(value, .5, places=14)
        self.assertEqual(fidelity(.5, 0, 1e308), 0)

    def test_invalid(self):
        invalid = (float('nan'), float('inf'), -float('inf'), 1j, '0', None, True)
        for bad in invalid:
            for args in ((bad, 0), (.5, bad)):
                with self.assertRaises(ValueError):
                    optimum(*args)
                with self.assertRaises(ValueError):
                    fidelity(*args, .5)
            with self.assertRaises(ValueError):
                fidelity(.5, 0, bad)
        for epsilon in (-1e-10, 1.0000001):
            with self.assertRaises(ValueError):
                optimum(epsilon, 0)
            with self.assertRaises(ValueError):
                fidelity(epsilon, 0, 1)


if __name__ == '__main__':
    unittest.main()
