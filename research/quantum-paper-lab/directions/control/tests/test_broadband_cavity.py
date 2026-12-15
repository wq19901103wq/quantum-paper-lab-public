"""Tests for the independent two-cavity broadband teleportation simulation."""
import pathlib
import sys
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from broadband_cavity import (commutation_error, evaluate, fidelity,
                               lossless_eq29, scattering, squeezed_coefficients,
                               variance_fidelity)


class TestBroadbandCavity(unittest.TestCase):
    def test_lossless_eq29(self):
        for epsilon in (0.0, 0.3, 0.7, 1.0):
            for omega in (-2.0, -0.4, 0.0, 0.7, 3.0):
                if epsilon == 1.0 and omega == 0.0:
                    continue
                s = scattering(epsilon, omega, 1.0)
                big, small = lossless_eq29(epsilon, omega)
                for actual, expected in ((s[0][0], big), (s[0][2], small),
                                         (s[1][0], small), (s[1][2], big)):
                    self.assertLess(abs(actual - expected), 1e-12)

    def test_lossy_four_input_commutation(self):
        for beta in (0.2, 0.5, 0.9):
            for epsilon, omega in ((0.0, 0.0), (0.4, 1.1), (0.9, -2.0), (1.0, 0.5)):
                self.assertLess(commutation_error(epsilon, omega, beta), 1e-12)

    def test_fidelity_eq77_78(self):
        cases = ((1.0, 1.0), (0.9, 0.97))
        for beta, eta2 in cases:
            for epsilon in (0.0, 0.1, 0.6, 1.0):
                for omega in (-2.0, 0.0, 0.8, 3.0):
                    expected = 1.0 / (2.0 - 4.0 * beta * epsilon
                                      / ((1.0 + epsilon) ** 2 + omega * omega)
                                      + (1.0 - eta2) / eta2)
                    self.assertLess(abs(fidelity(epsilon, omega, beta, eta2) - expected),
                                    1e-12)
                    self.assertAlmostEqual(fidelity(epsilon, omega, beta, eta2),
                                           fidelity(epsilon, -omega, beta, eta2), delta=1e-14)

    def test_critical_squeezed_eigenchannel(self):
        v5, f5 = variance_fidelity(1.0, 0.0, 1.0, 1.0)
        self.assertLess(abs(v5), 1e-15)
        self.assertLess(abs(f5 - 1.0), 1e-15)
        u, v = squeezed_coefficients(1.0, 0.0, 0.9)
        self.assertLess(abs(u + 0.1), 1e-15)
        self.assertLess(abs(v - 0.3), 1e-15)
        v7, f7 = variance_fidelity(1.0, 0.0, 0.9, 0.97)
        expected = 1.0 / (2.0 - 0.9 + 0.03 / 0.97)
        self.assertLess(abs(f7 - expected), 1e-15)
        self.assertGreater(v7, 0.0)
        with self.assertRaises(ZeroDivisionError):
            scattering(1.0, 0.0, 1.0)

    def test_end_to_end_metrics(self):
        rows, metrics = evaluate()
        self.assertEqual(metrics["figures"]["fig5_quantum"]["points"], 291)
        self.assertEqual(metrics["figures"]["fig7_quantum"]["points"], 285)
        self.assertEqual(metrics["figures"]["fig5_classical"]["points"], 25)
        self.assertEqual(metrics["figures"]["fig7_classical"]["points"], 25)
        self.assertTrue(all(row["within"] for row in rows))
        self.assertFalse(metrics["paper_reproduced"])
        checks = metrics["checks"]
        self.assertTrue(checks["lossless_eq29"])
        self.assertTrue(checks["lossy_commutation"])
        self.assertTrue(checks["critical"])
        self.assertTrue(checks["eq62_printed_values"])
        self.assertFalse(checks["eq62_conversion"])
        self.assertLess(abs(metrics["eq62"]["omega_delta"] + 0.05873417721518981), 1e-12)

    def test_input_validation(self):
        for args in ((-0.1, 0.0), (1.1, 0.0), (0.5, float("inf"))):
            with self.assertRaises(ValueError):
                fidelity(*args)
        with self.assertRaises(ValueError):
            fidelity(0.5, 0.0, beta=0.0)
        with self.assertRaises(ValueError):
            fidelity(0.5, 0.0, eta2=1.1)


if __name__ == "__main__":
    unittest.main()
