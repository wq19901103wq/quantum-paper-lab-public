"""Check lattice phase sign, site identity and the original phase optimizer."""
import os
from pathlib import Path
import sys
import tempfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from author_detection import positions, psf_design
from author_phase_detection import PhaseStateReconstruction


def test_image_phase_and_zero_phase_equivalence():
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.setdefault('LIBICS_CONFIG_DIR', tmp)
        os.environ.setdefault('MPLCONFIGDIR', tmp)
        yy, xx = np.mgrid[-20:21, -20:21]
        psf = np.exp(-(xx ** 2 + yy ** 2) / (2 * 4 ** 2))
        psf /= psf.sum()
        ys, xs = positions(size=512, grid=15)
        amplitudes = np.random.default_rng(91).integers(0, 2, len(ys)) * 100.
        shift = np.array([3., -2.])
        shape = (512, 512)
        image = (psf_design(psf, shape, ys + shift[0], xs + shift[1]) @ amplitudes).reshape(shape)
        model = PhaseStateReconstruction(psf, ys, xs)
        zero, zero_shift = model.scores_at_phase(image, [0., 0.])
        np.testing.assert_allclose(zero, model.scores(image), atol=1e-10)
        np.testing.assert_allclose(zero_shift, 0., atol=1e-10)
        # The author's phase is an image reference expressed in lattice units:
        # positive pixel translation gives negative phase, not positive phase.
        expected, pixel_shift = model.scores_at_phase(image, -shift / 20.)
        np.testing.assert_allclose(pixel_shift, shift, atol=1e-10)
        np.testing.assert_allclose(expected, amplitudes, atol=.01)
        estimated, info = model.estimate_scores(image)
        np.testing.assert_allclose(info['shift_pixels'], shift, atol=1e-8)
        np.testing.assert_allclose(estimated, amplitudes, atol=.01)
