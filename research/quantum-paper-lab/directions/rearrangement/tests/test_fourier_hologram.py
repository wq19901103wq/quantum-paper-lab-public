"""Physical conventions, loss definition and trainable global block."""
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from fourier_hologram import (FourierBlock, PhaseUNet, farfield_intensity,
                             npcc_loss, optical_metrics, static_targets)


class FourierHologramTests(unittest.TestCase):
    def test_plane_wave_power_and_location(self):
        x = torch.arange(32)[None, :].expand(32, 32) - 16
        phase = (2 * torch.pi * 3 * x / 32)[None, None]
        intensity = farfield_intensity(phase)[0, 0].numpy()
        self.assertEqual(np.unravel_index(intensity.argmax(), intensity.shape), (16, 19))
        self.assertAlmostEqual(float(intensity.sum()), 1024, places=3)
        self.assertAlmostEqual(float(intensity[16, 19]), 1024, places=3)

    def test_npcc_and_metrics_independent_examples(self):
        target = torch.tensor([[[[0., 1.], [1., 0.]]]])
        self.assertAlmostEqual(float(npcc_loss(3 * target + 4, target)), 0, places=6)
        self.assertAlmostEqual(float(npcc_loss(1 - target, target)), 2, places=6)
        metrics = optical_metrics(np.array([[2., 1.], [1., 0.]]),
                                  np.array([[0., 1.], [1., 0.]]))
        self.assertEqual(metrics, dict(efficiency=.5, uniformity=1., percent_std=0.))

    def test_spectral_gradients_and_global_reach(self):
        torch.manual_seed(1)
        block = FourierBlock(2, 3)
        x = torch.randn(1, 2, 16, 16, requires_grad=True)
        block(x).square().mean().backward()
        self.assertTrue(torch.isfinite(block.weights.grad).all())
        self.assertGreater(float(block.weights.grad[0].abs().sum()), 0)
        self.assertGreater(float(block.weights.grad[1].abs().sum()), 0)
        self.assertTrue(torch.isfinite(x.grad).all())

    def test_models_and_sampling(self):
        targets = static_targets(4, 32, 25, 17)
        np.testing.assert_array_equal(targets, static_targets(4, 32, 25, 17))
        np.testing.assert_array_equal(targets.sum((1, 2, 3)), [25] * 4)
        for fourier in (True, False):
            model = PhaseUNet(width=4, depth=2, modes=3, fourier=fourier)
            phase = model(torch.from_numpy(targets))
            self.assertEqual(phase.shape, targets.shape)
            self.assertLessEqual(float(phase.abs().max()), np.pi)
            loss = npcc_loss(farfield_intensity(phase), torch.from_numpy(targets))
            loss.backward()
            self.assertTrue(all(torch.isfinite(p.grad).all() for p in model.parameters()))


if __name__ == '__main__':
    torch.set_num_threads(1)
    unittest.main()
