"""Checks for the three-level transmon and DRAG baseline."""
import math
import sys
import unittest
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import robust_qutrit as rq  # noqa: E402


class RobustQutritTests(unittest.TestCase):
    def setUp(self):
        torch.set_default_dtype(torch.float64)
        torch.set_num_threads(2)

    def test_zero_anharmonic_coupling_matches_pi_over_2_rotation(self):
        # With lambda=0 and Delta=0 the qubit block is a resonant pi/2 rotation.
        u = rq.qutrit_propagate(rq.rectangular_iq(64)[None, :], torch.tensor([0.0]),
                                steps=64, lam=0.0, delta_anharmonicity=0.0)[0]
        self.assertAlmostEqual(u[0, 0].real.item(), 1 / math.sqrt(2), places=6)
        self.assertAlmostEqual(u[1, 0].abs().item(), 1 / math.sqrt(2), places=6)
        self.assertAlmostEqual(u[2, 0].abs().item(), 0.0, places=12)
        betas = torch.linspace(0, 2 * math.pi, 91)
        transfer = rq.max_transfer(u[None], betas)
        self.assertAlmostEqual(transfer.item(), 1.0, places=6)

    def test_hann_drag_endpoints_and_quadrature_sign(self):
        iq = rq.drag_iq("hann", 128, scale=1.0, tp_us=.020)
        self.assertAlmostEqual(iq[0].real.item(), iq[-1].real.item(), places=12)
        delta = -2 * math.pi * 222.34 * .020
        self.assertLess(iq.imag[96].item() * delta, 0.0)
        # Integral of I over [-pi, pi] equals pi/2, giving a resonant pi/2 pulse.
        self.assertAlmostEqual(iq.real.sum().item() * (2 * math.pi / 128), math.pi / 2, places=6)

    def test_window_threshold(self):
        detuning = torch.tensor([-2.0, -1.0, 0.0, 1.0])
        self.assertIsNone(rq.window_mhz(detuning, torch.tensor([.98, .99, .99, .97])))
        self.assertEqual(rq.window_mhz(detuning, torch.tensor([.98, .991, .995, .97])), [-1.0, 0.0])


if __name__ == "__main__":
    unittest.main()
