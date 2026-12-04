"""Numerical checks for Fourier propagation, WGS extraction and phase-only output."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from hologram_ai import (HologramCNN, encode_input, evaluate_prediction,
                         hologram_loss, make_targets, phase_error,
                         fft_field, ifft_field, sample_farfield,
                         sample_bilinear, splat_bilinear, wgs_field)


class HologramAiTests(unittest.TestCase):
    def test_bilinear_splat_and_sample(self):
        """整数格点 splat 后采样精确还原；半格点按权重分配。"""
        grid = np.zeros((5, 5))
        splat_bilinear(grid, [2.0], [2.0], [1.0])
        self.assertEqual(grid[2, 2], 1.0)
        grid2 = np.zeros((5, 5))
        splat_bilinear(grid2, [1.5], [1.5], [1.0])
        self.assertAlmostEqual(grid2[1, 1] + grid2[1, 2]
                               + grid2[2, 1] + grid2[2, 2], 1.0)
        self.assertAlmostEqual(grid2[1, 1], 0.25)
        np.testing.assert_allclose(
            sample_bilinear(grid, [2.0, 2.0], [2.0, 2.0]), [1.0, 1.0])

    def test_wgs_supervision_quality(self):
        """WGS must concentrate power, balance weights and return a central crop."""
        image, spots = 32, 8
        rng = np.random.default_rng(3)
        ys, xs, weights, phases = make_targets(spots, rng, image,
                                               off_probability=0.3)
        amp, phi, hologram, phases, diag = wgs_field(weights, ys, xs, image,
                                       iterations=100, seed=1, expand=8)
        self.assertEqual(amp.shape, (image, image))
        np.testing.assert_allclose(np.abs(hologram), 1.0, atol=2e-7)
        roundtrip = fft_field(hologram)
        np.testing.assert_allclose(roundtrip, amp * np.exp(1j * phi),
                                   rtol=1e-4, atol=1e-4)
        self.assertEqual(diag['full_grid'], 256)
        self.assertLessEqual(diag['coordinate_quantization_max_px'], 1/16)
        self.assertGreater(diag['full_target_power_fraction'], .70)
        self.assertLess(diag['full_relative_intensity_cv'], .05)
        metrics = evaluate_prediction(amp, phi, weights, phases, ys, xs)
        self.assertLess(metrics['hologram_amplitude_ripple'], 1e-3)

    def test_extracted_phase_is_full_grid_phase(self):
        weights = np.array([1., .5, 0.])
        ys, xs = np.array([5., 12., 8.]), np.array([4., 11., 8.])
        amp, phi, holo, phases, _ = wgs_field(weights, ys, xs, 16, expand=1, seed=2)
        full = fft_field(holo)
        np.testing.assert_allclose(phases[:2], np.angle(full[ys[:2].astype(int), xs[:2].astype(int)]), atol=1e-6)
        self.assertEqual(phases[2], 0.)
        encoded = encode_input(weights, np.array([.3, .7, 2.]), ys, xs, 16)
        self.assertEqual(encoded[1, 8, 8], 0.)

    def test_fourier_conventions_and_projection(self):
        rng = np.random.default_rng(4)
        holo = rng.normal(size=(16, 16)) + 1j*rng.normal(size=(16, 16))
        far = fft_field(holo)
        np.testing.assert_allclose(ifft_field(far), holo, atol=1e-12)
        ys, xs = np.array([0., 6., 12., 15.]), np.array([3., 15., 7., 0.])
        np.testing.assert_allclose(sample_farfield(holo, ys, xs),
                                   far[ys.astype(int), xs.astype(int)], atol=1e-12)
        projected = np.exp(1j*np.angle(holo))
        params = (np.ones(4), np.zeros(4), ys, xs)
        got = evaluate_prediction(np.abs(far), np.angle(far), *params)
        expected_far = fft_field(projected)
        expected = evaluate_prediction(np.abs(expected_far), np.angle(expected_far), *params, project_phase_only=False)
        for key in ('amplitude_relative_error', 'phase_error_std_rad', 'global_position_bias_px'):
            self.assertAlmostEqual(got[key], expected[key])
        self.assertGreater(got['hologram_amplitude_ripple'], .2)
        self.assertLess(expected['hologram_amplitude_ripple'], 1e-12)

    def test_loss_and_model_structure(self):
        """损失为振幅 L1 + 相位 L2；网络输出 2 通道位置域图。"""
        import torch
        pred = torch.zeros(2, 2, 16, 16)
        target = torch.zeros(2, 2, 16, 16)
        pred[:, 0] = 1.0
        target[:, 0] = 2.0   # 振幅差 1 → L1 贡献 1
        target[:, 1] = 1.0   # 相位差 1 → L2 贡献 1
        self.assertAlmostEqual(float(hologram_loss(pred, target)), 2.0)
        model = HologramCNN(16)
        out = model(torch.zeros(3, 2, 16, 16))
        self.assertEqual(tuple(out.shape), (3, 2, 16, 16))
        metrics = evaluate_prediction(np.ones((16, 16)), np.zeros((16, 16)),
                                      np.array([1.0]), np.array([0.0]),
                                      np.array([8.0]), np.array([8.0]))
        for key in ('amplitude_relative_error', 'phase_error_std_rad',
                    'intensity_uniformity', 'hologram_amplitude_ripple'):
            self.assertIn(key, metrics)


if __name__ == '__main__':
    unittest.main()
