import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import w_common_angle as model


class CommonAngleTests(unittest.TestCase):
    def test_joint_interval_and_minimum_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = model.run(Path(tmp) / "metrics.json")
        self.assertEqual(len(result["common_delta_intervals"]), 1)
        interval = result["common_delta_intervals"][0]
        self.assertAlmostEqual(interval["low"], 0.02946, delta=0.0001)
        self.assertAlmostEqual(interval["high"], 0.04975, delta=0.0001)
        self.assertAlmostEqual(result["minimum_absolute_offset"], interval["low"])

    def test_network_reaches_analytic_bound_at_endpoints_midpoint_and_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = model.run(Path(tmp) / "metrics.json")
        self.assertEqual(len(result["cases"]), 4)
        for case in result["cases"]:
            self.assertEqual(case["points"], 12)
            self.assertLess(case["max_input_constraint_error"], 1e-12)
            self.assertLess(case["max_network_analytic_difference"], 1e-12)
        self.assertTrue(all(c["within_tolerance"] == 12 for c in result["cases"][:3]))
        self.assertEqual(result["cases"][3]["within_tolerance"], 2)


if __name__ == "__main__":
    unittest.main()
