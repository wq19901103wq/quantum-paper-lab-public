"""Tests for broadband_direct.direct."""
import pathlib
import sys
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from broadband_direct import direct


def ref(eps, om, beta=1.0, eta2=1.0):
    V = 2.0 * (1.0 - 4.0 * eps * beta / ((1.0 + eps) ** 2 + om * om)
               + (1.0 - eta2) / eta2)
    return V, 1.0 / (1.0 + 0.5 * V)


class TestDirect(unittest.TestCase):
    def check(self, eps, om, beta=1.0, eta2=1.0):
        Vx, Vp, F = direct(eps, om, beta, eta2)
        V, Fe = ref(eps, om, beta, eta2)
        for val, exp in ((Vx, V), (Vp, V), (F, Fe)):
            self.assertAlmostEqual(val, exp, delta=1e-9)

    def test_lossless(self):
        for eps in (0.0, 0.5, 1.0):
            for om in (0.0, 0.3, -0.3, 2.0):
                self.check(eps, om)

    def test_lossy(self):
        self.check(0.5, 0.5, 0.9, 0.97)
        self.check(1.0, 0.0, 0.9, 0.97)
        self.check(0.0, 1.0, 0.5, 0.97)

    def test_zero_pump(self):
        for eta2 in (1.0, 0.9, 0.5):
            self.check(0.0, 0.0, 1.0, eta2)

    def test_threshold(self):
        Vx, Vp, F = direct(1.0, 0.0)
        self.assertAlmostEqual(Vx, 0.0, delta=1e-9)
        self.assertAlmostEqual(Vp, 0.0, delta=1e-9)
        self.assertAlmostEqual(F, 1.0, delta=1e-9)

    def test_frequency_sign(self):
        r = direct(0.7, 0.4, 0.8, 0.9)
        s = direct(0.7, -0.4, 0.8, 0.9)
        for a, b in zip(r, s):
            self.assertAlmostEqual(a, b, delta=1e-9)

    def test_invalid(self):
        cases = (lambda: direct(-0.1, 0.0),
                 lambda: direct(1.1, 0.0),
                 lambda: direct(0.0, 0.0, beta=0.0),
                 lambda: direct(0.0, 0.0, beta=2.0),
                 lambda: direct(0.0, 0.0, eta2=0.0),
                 lambda: direct(0.0, 0.0, eta2=1.5),
                 lambda: direct(float("inf"), 0.0),
                 lambda: direct(0.0, float("nan")))
        for f in cases:
            with self.assertRaises(ValueError):
                f()


if __name__ == "__main__":
    unittest.main()
