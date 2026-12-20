import csv
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import douglas_photonic_crystal as dp


class DouglasPhotonicCrystal(unittest.TestCase):
    def test_bound_state_and_resonance(self):
        self.assertAlmostEqual(dp.bound_state_delta(-1.0), 1.0, places=12)
        cp = dp.cavity_params(-1.0)
        self.assertAlmostEqual(cp["Delta_c_beta"], 0.0, places=12)
        self.assertAlmostEqual(cp["P_e"], 0.5, places=12)
        self.assertGreater(dp.cavity_params(-10.0)["L_a"], dp.cavity_params(5.0)["L_a"])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dp.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertIn("Fig. 3(b) FDTD comparison", res["incomplete_targets"])
            self.assertTrue(res["momentum_space_pole_passed"])
            row = res["momentum_space_pole_checks"][0]
            self.assertEqual(row["Delta_beta"], -5.0)
            self.assertAlmostEqual(row["delta_integral"], 0.150770, places=6)

    def test_subunit_reference_does_not_hide_failed_pole_check(self):
        continuum = dp.momentum_space_bound_state
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            dp, "momentum_space_bound_state",
            side_effect=lambda db: 0.157278 if db == -5.0 else continuum(db),
        ):
            output = Path(tmp) / "metrics.json"
            res = dp.run(output)
            with output.with_name("comparison.csv").open() as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual(float(row["Delta_beta"]), -5.0)
            expected = (0.157278 - 0.150770) / 0.150770
            self.assertAlmostEqual(float(row["rel_diff"]), expected, places=5)
            self.assertAlmostEqual(res["momentum_space_pole_max_rel_diff"], expected, places=5)
            self.assertFalse(res["momentum_space_pole_passed"])
            self.assertFalse(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
