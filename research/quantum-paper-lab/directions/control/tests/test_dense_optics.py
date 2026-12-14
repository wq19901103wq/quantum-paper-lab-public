"""Tests for dense_optics.py (Braunstein & Kimble CV dense coding)."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import dense_optics


class TestDenseOpticsChannel(unittest.TestCase):
    """Simulated channel vs the closed forms, Eqs. (5)-(9)."""

    R = 8.0  # large squeezing: avoids e^{-2r} cancellation against e^{2r}

    def _sigma2_sweep(self):
        # n = 0, 0.05, ..., 10 (201 points, includes 0).
        return np.arange(0.0, 10.0 + 0.5 * 0.05, 0.05)

    def test_gain_closed_form(self):
        gain_expected = np.eye(2) / np.sqrt(2.0)
        for n in self._sigma2_sweep():
            gain, _, _ = dense_optics.channel(self.R, n)
            np.testing.assert_allclose(gain, gain_expected, rtol=0, atol=1e-9)

    def test_noise_closed_form(self):
        noise_expected = np.eye(2) * np.exp(-2.0 * self.R) / 4.0
        for n in self._sigma2_sweep():
            _, noise, _ = dense_optics.channel(self.R, n)
            np.testing.assert_allclose(noise, noise_expected, rtol=0, atol=1e-9)

    def test_marginal_closed_form(self):
        A = np.exp(-2.0 * self.R) / 4.0
        for n in self._sigma2_sweep():
            _, noise, marginal = dense_optics.channel(self.R, n)
            marginal_expected = (A + n / 4.0) * np.eye(2)
            np.testing.assert_allclose(marginal, marginal_expected, rtol=0, atol=1e-9)
            # the paper's form: marginal = noise + I * sigma2 / 4
            np.testing.assert_allclose(
                marginal, noise + (n / 4.0) * np.eye(2), rtol=0, atol=1e-9
            )

    def test_information_closed_form(self):
        for n in self._sigma2_sweep():
            info = dense_optics.information(self.R, n)
            expected = np.log(1.0 + n * np.exp(2.0 * self.R))
            self.assertLessEqual(abs(info - expected), 1e-9)


class TestDenseOpticsFlipSwap(unittest.TestCase):
    """flip / swap consistency and negative controls."""

    R = 8.0

    def test_flip_and_swap_together_equivalent_to_base(self):
        for n in (0.0, 0.5, 1.0, np.pi, 10.0):
            g0, n0, m0 = dense_optics.channel(self.R, n)
            gf, nf, mf = dense_optics.channel(self.R, n, flip=True, swap=True)
            np.testing.assert_allclose(gf, g0, rtol=0, atol=1e-12)
            np.testing.assert_allclose(nf, n0, rtol=0, atol=1e-12)
            np.testing.assert_allclose(mf, m0, rtol=0, atol=1e-12)
            i0 = dense_optics.information(self.R, n)
            if_ = dense_optics.information(self.R, n, flip=True, swap=True)
            self.assertLessEqual(abs(if_ - i0), 1e-12)

    def test_flip_alone_is_negative_control(self):
        n = 1.0
        noise_flip = np.eye(2) * np.exp(2.0 * self.R) / 4.0
        _, noise, _ = dense_optics.channel(self.R, n, flip=True)
        np.testing.assert_allclose(noise, noise_flip, rtol=0, atol=1e-9)

        info_flip = dense_optics.information(self.R, n, flip=True)
        info_base = dense_optics.information(self.R, n)
        self.assertLess(info_flip, info_base)
        expected = np.log(1.0 + n * np.exp(-2.0 * self.R))
        self.assertLessEqual(abs(info_flip - expected), 1e-9)

    def test_swap_alone_is_negative_control(self):
        n = 1.0
        noise_swap = np.eye(2) * np.exp(2.0 * self.R) / 4.0
        _, noise, _ = dense_optics.channel(self.R, n, swap=True)
        np.testing.assert_allclose(noise, noise_swap, rtol=0, atol=1e-9)

        info_swap = dense_optics.information(self.R, n, swap=True)
        info_base = dense_optics.information(self.R, n)
        self.assertLess(info_swap, info_base)
        expected = np.log(1.0 + n * np.exp(-2.0 * self.R))
        self.assertLessEqual(abs(info_swap - expected), 1e-9)

    def test_zero_sigma2_gives_zero_information(self):
        self.assertEqual(dense_optics.information(self.R, 0.0), 0.0)
        self.assertEqual(
            dense_optics.information(self.R, 0.0, flip=True, swap=True), 0.0
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
