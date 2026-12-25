"""Tests for the controlled floor-noise scan analysis (no retraining)."""
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE/"scripts"))

from sivak_scaling import read

import sivak_floor_sweep_analysis as fsa

FOLDER = HERE/"results/sivak-floor-sweep-20261225"
SAMPLES = {3: 2**17, 5: 2**18, 7: 2**20}


class SivakFloorSweep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = fsa.analyze(FOLDER)

    def test_all_arms_completed_with_correct_eval_budget(self):
        rows = self.metrics["slopes"]
        pooled = {(r["P"], r["arm"]): r for r in rows if r["d"] == "all"}
        self.assertEqual(len(pooled), 10)
        for r in pooled.values():
            self.assertIsNotNone(r["slope"])
        # Every periodic evaluation uses the sensitivity-batch budget
        # SAMPLES[d]; only the epoch-500 final eval may use 2**20.
        for d in (3, 5, 7):
            for p in (1, 10):
                for arm in ("f0.5", "f1", "f2", "f4", "gatepattern"):
                    job = FOLDER/f"P{p}_d{d}_{arm}"/f"P{p}_d{d}"
                    ev = read(job, "evaluation")
                    expected = np.where(ev.epoch == 500, 2**20, SAMPLES[d])
                    self.assertTrue(np.array_equal(ev.shots, expected),
                                    f"{job}: eval budget mismatch")

    def test_p1_gamma_increases_with_floor(self):
        c = self.metrics["checks"]
        self.assertTrue(c["p1_gamma_spread_over_levels"])
        pooled = {(r["P"], r["arm"]): r["slope"] for r in self.metrics["slopes"]
                  if r["d"] == "all"}
        seq = [pooled[(1, f"f{v:g}")] for v in (0.5, 1.0, 2.0, 4.0)]
        for a, b in zip(seq, seq[1:]):
            self.assertLess(a, b)
        self.assertGreater(c["p1_level_ratio_max_over_base"], 3.0)

    def test_pattern_effect_bounded_on_common_distances(self):
        c = self.metrics["checks"]
        for p in (1, 10):
            ratio = c[f"p{p}_pattern_over_base_common_d"]
            self.assertIsNotNone(ratio)
            self.assertLess(abs(ratio - 1.0), 0.15)

    def test_red_lines_not_reproduced_at_any_floor(self):
        for p in (1, 10):
            self.assertTrue(self.metrics["checks"][f"p{p}_red_line_not_reproduced"])

    def test_reference_arm_matches_sensitivity_anchor(self):
        # Budgets now align; only the exact-mean omega normalisation differs
        # from the archived sample-mean batch. P=10 agrees within ~1%.
        rows = {r["arm"]: r for r in self.metrics["slopes"]
                if r["d"] == "all" and r["P"] == 10}
        self.assertAlmostEqual(rows["f1"]["slope"], 1.150, delta=0.02)


if __name__ == "__main__":
    unittest.main()
