"""Independent checks for units, neighboring PSFs and the global-offset solve."""
import os
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from author_detection import psf_design, WeightedPSFFit, StateReconstruction
from atom_detection import simulate_images, gaussian_psf, gauss_newton_scores


class AuthorDetectionTests(unittest.TestCase):
    def test_gain_units(self):
        labels = np.ones((1, 1600), dtype=bool)
        one = simulate_images(labels, 5., np.random.default_rng(91), gaussian_psf(),
                              offset=0, read_sigma=0, gain=1.)
        quarter = simulate_images(labels, 5., np.random.default_rng(91), gaussian_psf(),
                                  offset=0, read_sigma=0, gain=.25)
        np.testing.assert_array_equal(quarter, one * 4)
        with self.assertRaises(ValueError):
            gauss_newton_scores(one[0], gaussian_psf(), gain=.25)

    def test_global_offset_and_overlap(self):
        yy, xx = np.mgrid[-12:13, -12:13]
        psf = np.exp(-(xx**2 + yy**2) / (2 * 5**2))
        psf /= psf.sum()
        ys, xs = np.array([20, 20, 32]), np.array([20, 32, 20])
        fitter = WeightedPSFFit(psf, (52, 52), ys, xs, gain=.11)
        electrons = np.array([120., 0., 70.])
        image = (fitter.a @ (electrons / .11)).reshape((52, 52)) + 197.3
        # Nonzero off-diagonal Gram element proves this test includes crosstalk.
        self.assertGreater((fitter.a.T @ fitter.a)[0, 1], 0)
        for mode in ('paper', 'camera'):
            fitted, trace = fitter.fit(image, variance=mode)
            np.testing.assert_allclose(fitted * .11, electrons, atol=1e-4)
            self.assertAlmostEqual(trace[-1]['offset_adu'], 197.3, places=5)

    def test_author_projector_known_phase(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ.setdefault('LIBICS_CONFIG_DIR', tmp)
            os.environ.setdefault('MPLCONFIGDIR', tmp)
            yy, xx = np.mgrid[-20:21, -20:21]
            psf = np.exp(-(xx**2 + yy**2) / (2 * 6**2))
            psf /= psf.sum()
            ys, xs = (a.ravel() for a in np.meshgrid([100, 120, 140], [100, 120, 140], indexing='ij'))
            expected = np.array([0., 3., 0., 4., 7., 2., 0., 5., 0.])
            image = (psf_design(psf, (241, 241), ys, xs) @ expected).reshape((241, 241))
            projector = StateReconstruction(psf, ys, xs)
            # The public 61px crop discards inverse-projector tails. It is an
            # approximation, even with noiseless inputs and an exact PSF.
            np.testing.assert_allclose(projector.scores(image), expected, atol=.01)
            projector.projector.crop_cache((163, 163))
            np.testing.assert_allclose(projector.scores(image), expected, atol=1e-6)


if __name__ == '__main__':
    unittest.main()
