import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from parker_phase import Readout, Z, probabilities
from parker_surfaces import integral, initial, spectrum


class ParkerReadoutTests(unittest.TestCase):
    def test_absolute_density_against_gate_quadrature(self):
        gram = np.array([[1, np.exp(-2)], [np.exp(-2), 1]])
        for mu in (0, .5):
            for a, b in ((.9, -.23), (1.74, .61)):
                coeff = integral(a, b, mu, limit=10, rate=40)
                # Raw quadrature has neither the Fourier prefactor nor Gaussian L1 normalization.
                squared_norm = np.linalg.multi_dot(
                    [coeff.ravel().conj(), np.kron(gram, gram), coeff.ravel()]
                ).real
                normalizer = 2 / (np.pi**2 * Z**2)
                if mu:
                    normalizer /= np.pi * mu**2
                entropy, density = Readout(mu).evaluate(a, b)
                self.assertAlmostEqual(entropy, spectrum(coeff), places=12)
                self.assertAlmostEqual(density, squared_norm * normalizer, places=12)

    def test_roots_cross_the_input_entropy_in_both_resolutions(self):
        for mu in (0, .5):
            readout = Readout(mu)
            for b in (-.2, .2, .6):
                roots = readout.crossings(b, np.pi / 2)
                self.assertEqual(len(roots), 2)
                for root in roots:
                    entropy, _ = readout.evaluate(root, b)
                    self.assertAlmostEqual(entropy, initial(.3, 1), places=12)
                    before = readout.evaluate(root - 1e-5, b)[0] - initial(.3, 1)
                    after = readout.evaluate(root + 1e-5, b)[0] - initial(.3, 1)
                    self.assertLess(before * after, 0)

    def test_coordinate_counterexample_and_jacobian(self):
        readout = Readout(.5)
        x = .3 * np.pi
        self.assertLess(readout.evaluate(x, -.2)[0], initial(.3, 1))
        self.assertGreater(readout.evaluate(x / readout.h, -.2)[0], initial(.3, 1))
        a = np.linspace(-np.pi / 2, np.pi / 2, 601)
        phase = readout.h * a
        rho_a = readout.evaluate(a, -.2)[1]
        rho_phase = readout.evaluate(phase / readout.h, -.2)[1] / readout.h
        self.assertAlmostEqual(np.trapz(rho_a, a), np.trapz(rho_phase, phase), places=14)
        self.assertGreater(abs(np.trapz(rho_phase, phase) - np.trapz(rho_phase, a)), .01)

    def test_ideal_normalization_and_finite_width_failure(self):
        self.assertAlmostEqual(Readout(0).mass(), 1, places=14)
        finite = Readout(.5)
        self.assertLess(finite.mass(), 1)
        masses = probabilities(finite, 500)
        self.assertAlmostEqual(masses["total"], finite.mass(), places=5)
        self.assertGreater(masses["positive_phase_window"], masses["positive_a_window"])


if __name__ == "__main__":
    unittest.main()
