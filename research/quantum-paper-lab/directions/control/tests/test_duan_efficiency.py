import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "duan_efficiency.py"
spec = importlib.util.spec_from_file_location("duan_efficiency", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class EfficiencyTests(unittest.TestCase):
    def test_full_k_distribution_and_sums(self):
        result = module.analyze(module.CASES[1])
        dist = result["k_distribution_direct_occupancy"]
        self.assertEqual(len(dist), 6)
        self.assertEqual([x["assignment_count"] for x in dist],
                         [30240, 252000, 648000, 648000, 252000, 30240])
        self.assertAlmostEqual(sum(x["probability_at_nominal_eta"] for x in dist),
                               result["probability_all_occupancy_events"], places=16)
        self.assertAlmostEqual(result["models"]["direct_occupancy_entangled"]
                               ["p_at_nominal_eta"], 0.00018, places=16)

    def test_joint_rounding_intervals_retain_original_criterion(self):
        result = module.run()
        self.assertTrue(result["criterion_unchanged"])
        for row in result["cases"]:
            for model in row["models"].values():
                self.assertIsNotNone(model["strict_eta_interval_from_joint_rounding"])
        paper5 = result["cases"][1]["models"]["paper_formula"]
        self.assertFalse(paper5["p_within_original_tolerance"])
        self.assertFalse(paper5["trials_within_original_tolerance"])


    def test_joint_interval_endpoints_and_pulse(self):
        for case in module.CASES:
            row = module.analyze(case)
            for model in row["models"].values():
                for eta, p in zip(model["strict_eta_interval_from_joint_rounding"],
                                  row["joint_probability_interval"], strict=True):
                    self.assertAlmostEqual(model["coefficient"] * eta**row["n"], p, places=14)
                    self.assertLessEqual(abs(1/p-row["trials"]), row["trials_tol"]+1e-9)
            self.assertTrue(all(row["integer_percent_window_feasible_by_model"].values()))
            self.assertAlmostEqual(row["pulse_ns_from_printed_mean"]*row["m"]*row["trials"],
                                   row["time_ms"]*1e6, places=6)
        self.assertEqual(module.analyze(module.CASES[0])["models"]["paper_formula"]
                         ["nominal_eta_distance"], 0)


if __name__ == "__main__":
    unittest.main()
