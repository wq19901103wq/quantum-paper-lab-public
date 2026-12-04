"""三个用例覆盖模拟-ROI 可分性、GN 恢复光电子数与历史参照曲线行为。"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from atom_detection import (PHOTOELECTRON_RATE, cr_bound_fn,
                            gauss_newton_scores, gaussian_psf, roi_scores,
                            simulate_images, site_positions)


class AtomDetectionTests(unittest.TestCase):
    def test_simulation_roi_separable(self):
        """长曝光下占据位点的 ROI 分数应显著高于空位点。"""
        rng = np.random.default_rng(0)
        psf = gaussian_psf()
        labels = (rng.random((4, 1600)) < 0.5)
        images = simulate_images(labels, 80., rng, psf)
        scores = roi_scores(images)
        occupied = scores[labels]
        empty = scores[~labels]
        self.assertGreater(occupied.mean(), empty.mean() + 100.)

    def test_gauss_newton_recovers_photoelectrons(self):
        """GN 恢复的光电子数与真实占据一致，且量级接近理论计数。"""
        rng = np.random.default_rng(1)
        psf = gaussian_psf()
        labels = (rng.random((2, 1600)) < 0.5)
        images = simulate_images(labels, 80., rng, psf)
        expected = PHOTOELECTRON_RATE * 0.08
        recovered = gauss_newton_scores(images[0], psf)
        self.assertGreater(recovered[labels[0]].mean(),
                           recovered[~labels[0]].mean() + expected * 0.5)
        self.assertAlmostEqual(
            recovered[labels[0]].mean(), expected, delta=expected * 0.3)

    def test_cr_bound_curve_behavior(self):
        """历史参照曲线随光电子数下降；此测试不说明它是论文 CR 界。"""
        k = np.array([10., 50., 120.])
        fn = cr_bound_fn(k)
        self.assertTrue(np.all(np.diff(fn) < 0))
        self.assertTrue(np.all((fn > 0) & (fn < 1)))


if __name__ == '__main__':
    unittest.main()
