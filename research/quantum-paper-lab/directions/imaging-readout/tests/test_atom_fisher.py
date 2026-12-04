"""Independent limits and numerical checks for the Poisson--Gaussian model."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from atom_fisher import pixel_pdf, scalar_information, psf_design, fisher_matrix, normal_threshold


class FisherTests(unittest.TestCase):
    def test_density_derivative_and_mass(self):
        q = np.arange(-30, 200, .05)
        lam, h = 2.3, 1e-5
        p, dp = pixel_pdf(q, lam, epsilon=1e-12)
        plus = pixel_pdf(q, lam+h, epsilon=1e-12)[0]
        minus = pixel_pdf(q, lam-h, epsilon=1e-12)[0]
        np.testing.assert_allclose(dp, (plus-minus)/(2*h), atol=1e-10, rtol=1e-7)
        self.assertAlmostEqual(float(np.trapz(p, q)), 1., places=9)
        self.assertAlmostEqual(float(np.trapz(dp, q)), 0., places=9)

    def test_resolved_poisson_limit(self):
        # When read noise is much smaller than the count spacing, k is resolved.
        for lam in [.1, 1., 8.]:
            info, mass = scalar_information(lam, gain=1., sigma=.05, dq=.005, epsilon=1e-12)
            self.assertAlmostEqual(info*lam, 1., places=7)
            self.assertAlmostEqual(mass, 1., places=10)

    def test_noise_reduces_information_and_quadrature_converges(self):
        for lam in [7.47303e-5, .0002, .001, .1, 1., 4.]:
            info, _ = scalar_information(lam)
            fine, _ = scalar_information(lam, dq=.05, epsilon=1e-14)
            self.assertLess(info, 1/lam)
            self.assertLess(abs(info/fine-1), 1e-6)

    def test_clipped_columns_and_nuisance_bound(self):
        psf = np.ones((5, 5))/25
        x = psf_design(psf, size=7, positions=(0, 3, 6))
        self.assertAlmostEqual(x[:, 0].sum(), .36)
        self.assertAlmostEqual(x[:, 4].sum(), 1.)
        matrix = fisher_matrix(x, np.linspace(.3, 1., 49))
        self.assertGreater(np.linalg.eigvalsh(matrix)[0], 0)
        self.assertGreaterEqual(np.linalg.inv(matrix)[4, 4], 1/matrix[4, 4])

    def test_gaussian_threshold_known_case_and_stationarity(self):
        result = normal_threshold(10., 4., 4.)
        self.assertAlmostEqual(result['threshold'], 5.)
        self.assertAlmostEqual(result['fp'], result['fn'])
        from scipy.stats import norm
        t = normal_threshold(10., 4., 16.)['threshold']
        self.assertAlmostEqual(norm.pdf(t/2)/2, norm.pdf((t-10)/4)/4)


if __name__ == '__main__':
    unittest.main()
