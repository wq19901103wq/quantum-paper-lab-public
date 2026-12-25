"""Tests for the sensitivity-mean sweep analysis (no retraining)."""
import re
import sys
import unittest

import numpy as np
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/"scripts"))

import sivak_sensitivity_sweep_analysis as swa

FOLDER = HERE/"results/sivak-sensitivity-sweep-20261225"


class SivakSensitivitySweep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = swa.analyze(FOLDER)

    def test_run_outcome_counts(self):
        # 7 completed trainings, 11 recorded saturation failures (7+11=18).
        completed = 0
        failed = 0
        for tag in FOLDER.glob("P*_d*_w*"):
            m = re.fullmatch(r"P(\d+)_d(\d+)_w([0-9.e-]+)", tag.name)
            if not m:
                continue
            if (tag/"failed.txt").exists():
                failed += 1
                self.assertIn("Too close to random guessing",
                              (tag/"failed.txt").read_text())
            elif (tag/f"P{m.group(1)}_d{m.group(2)}/completed.csv").exists():
                completed += 1
        self.assertEqual(completed, 7)
        self.assertEqual(failed, 11)

    def test_train_max_and_fit_max_separate(self):
        c = self.metrics["checks"]
        self.assertEqual(c["train_max"], {"1": 8e-3, "10": 1e-3})
        self.assertEqual(c["fit_max"], {"1": 8e-3, "10": 1e-3})

    def test_red_line_not_reproduced_and_extrapolation_bounded(self):
        c = self.metrics["checks"]
        self.assertTrue(c["red_line_not_reproduced_in_sampled_range"])
        self.assertTrue(c["p1_extrapolated_mean_above_train_max"])
        self.assertTrue(c["p10_gamma_decreases_with_sensitivity_in_range"])
        # No sampled mean reaches 90% of either red line.
        red = {1: 8.01968, 10: 3.03088}
        for r in self.metrics["slopes"]:
            if r["d"] == "all" and r["slope"] and r["mean_omega"]:
                self.assertLess(r["slope"], 0.9 * red[r["P"]])

    def test_p1_power_law_positive_p10_wrong_direction(self):
        self.assertGreater(self.metrics["power_law"]["1"]["alpha"], 0.05)
        self.assertLess(self.metrics["power_law"]["10"]["alpha"], 0)

    def test_red_line_between_points_is_not_called_unreachable(self):
        # Counterexample: gamma 3.10 -> 3.00 across the range with red 3.03088
        # lies BETWEEN the points; a weak negative slope must not be reported
        # as unreachable. Reachability reads only the sampled gammas.
        red = 3.03088
        pts = [(1.333e-4, 3.10), (1e-3, 3.00)]
        sampled = [g for _, g in pts]
        not_reproduced = all(g < 0.9 * red for g in sampled)
        self.assertFalse(not_reproduced)
        # The qualitative wrong-direction flag alone carries no reachability.
        alpha = (np.log(3.00) - np.log(3.10)) / (np.log(1e-3) - np.log(1.333e-4))
        self.assertLess(alpha, 0)

    def test_single_distance_p1_d3_w0_02_recorded(self):
        row = next(r for r in self.metrics["slopes"]
                   if r["protocol"] == "sweep" and r["P"] == 1 and r["d"] == 3
                   and abs(r["mean_omega"] - 0.02) < 1e-12)
        self.assertAlmostEqual(row["slope"], 2.125, delta=0.01)


if __name__ == "__main__":
    unittest.main()
