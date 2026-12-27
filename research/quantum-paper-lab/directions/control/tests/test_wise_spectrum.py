"""Unit checks for scripts/wise_spectrum_lstm.py."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np

SPEC = importlib.util.spec_from_file_location(
    "wise_spectrum_lstm",
    Path(__file__).resolve().parent.parent / "scripts" / "wise_spectrum_lstm.py")
ws = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ws)


class TestWiseSpectrum(unittest.TestCase):
    def test_hahn_filter_zero_pulse(self):
        # tau_pi -> 0 limit: F = 16 sin^4(ωt/4).
        t = 100e-6
        w = np.logspace(3, 8, 500)
        saved = ws.TAU_PI
        try:
            ws.TAU_PI = 1e-15
            f = ws.hahn_filter(w, t)
        finally:
            ws.TAU_PI = saved
        ref = 16.0 * np.sin(w * t / 4) ** 4
        self.assertTrue(np.allclose(f, ref, rtol=1e-6))

    def test_chi_white_noise(self):
        # White noise S = S0: chi(t) = S0 t / 4 for the zero-pulse Hahn filter.
        saved = ws.TAU_PI
        try:
            ws.TAU_PI = 1e-15
            s0 = 1e-6
            chi = ws.chi_from_spectrum(ws.W_INT, np.full_like(ws.W_INT, s0),
                                       t_grid=np.array([50e-6, 200e-6]))
        finally:
            ws.TAU_PI = saved
        self.assertTrue(np.allclose(chi, s0 * np.array([50e-6, 200e-6]) / 4,
                                    rtol=1e-3))

    def test_stretched_class_definition(self):
        # The stretched class target is the delta-approx inversion of the
        # analytic stretched-exponential decay (t/T2)^p, evaluated on W_OUT.
        rng = np.random.default_rng(4)
        spectrum, chi_fwd, (t2, p) = ws.make_stretched(rng)
        t = math.pi / ws.W_OUT
        expect = math.pi * (t / t2) ** p / t
        self.assertTrue(np.allclose(spectrum, expect, rtol=1e-12))
        # The forward decay differs from the original stretched exponential,
        # which is what gives the delta-approx a nonzero error on this class.
        chi_stretch = (ws.T_GRID / t2) ** p
        self.assertGreater(np.abs(chi_fwd - chi_stretch).max(), 1e-3)

    def test_t2_calibration(self):
        # Every generated spectrum must cross chi = 1 inside the T2 range.
        rng = np.random.default_rng(9)
        for make in (ws.make_one_over_f, ws.make_lorentzian):
            for _ in range(5):
                _, chi, _ = make(rng)
                t_star = np.interp(1.0, chi, ws.T_GRID)
                self.assertGreaterEqual(t_star, ws.T2_RANGE[0] * 0.95)
                self.assertLessEqual(t_star, ws.T2_RANGE[1] * 1.05)

    def test_delta_approx_recovers_spectrum_when_exact(self):
        # If the delta-approx samples lie exactly on a smooth spectrum,
        # evaluating at the same ω grid must return it (nodes coincide).
        w = ws.W_OUT
        s_true = 3e-6 / (1 + (w * 2e-6) ** 2)
        t_grid = math.pi / w
        chi = s_true * t_grid / math.pi  # inversion of Eq. (3)
        back = ws.delta_approx(chi, t_grid=t_grid)
        err = np.abs(back / s_true - 1)
        self.assertLess(err.max(), 0.05)


if __name__ == "__main__":
    unittest.main()
