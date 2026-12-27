import unittest
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import wise_echo


class WiseEchoTests(unittest.TestCase):
    def test_analytic_delta_exponent_direction(self):
        # Eq. (3): pi*(t/T2)^p/t, with t=pi/omega, has power 1-p.
        for p in (0.8, 0.9):
            slope = 1 - p
            self.assertGreater(slope, 0)
            values = np.logspace(3, 6, 20) ** slope
            self.assertTrue(np.all(np.diff(values) > 0))
        self.assertEqual(1 - 1.0, 0.0)

    def test_forward_kernel_calibration_grid_and_reproduction_size(self):
        self.assertEqual(wise_echo.N, 8500)
        self.assertEqual(len(wise_echo.T), 100)
        self.assertEqual(len(wise_echo.W), 4096)
        k = wise_echo.kernel()
        shape = wise_echo.W ** (1 - 0.9)
        chi = k @ shape
        t2 = 300e-6
        amp = 1 / np.interp(t2, wise_echo.T, chi)
        calibrated = amp * chi
        self.assertAlmostEqual(np.interp(t2, wise_echo.T, calibrated), 1.0, places=12)
        self.assertGreater(calibrated[-1], 1.0)

    def test_8500_sample_counterexample_to_table_i_baseline(self):
        result = wise_echo.run()
        observed = result["t2_calibrated"]
        paired = result["paired_test"]
        self.assertEqual(paired["original_outside"], 1748)
        self.assertLess(paired["max_abs_replay_minus_archive_pp"], 1e-9)
        self.assertLess(paired["max_abs_calibrated_minus_replay_pp"], 1e-9)
        self.assertLess(paired["max_abs_T2_interpolation_error_us"], 1e-9)
        self.assertEqual(result["n"], 8500)
        self.assertEqual(observed["outside_120_600_count"], 0)
        self.assertGreater(observed["delta_mape_percent_mean"], 60.0)
        self.assertGreater(
            result["comparison"]["new_minus_paper_mean_sd_percentage_points"][0],
            40.0,
        )


if __name__ == "__main__":
    unittest.main()
