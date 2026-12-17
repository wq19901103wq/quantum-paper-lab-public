import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "duan_endpoints.py"
spec = importlib.util.spec_from_file_location("duan_endpoints", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class EndpointTests(unittest.TestCase):
    def test_targets_joint_probability_and_mean_rounding(self):
        for case in module.CASES:
            result = module.analyze(case)
            lo, hi = result["joint_interval"]
            self.assertLessEqual(lo, hi)
            for model in result["models"].values():
                interval = model["endpoint_misacceptance_fraction_interval"]
                self.assertIsNotNone(interval)
                for returned in model["endpoint_fraction_at_interval_ends"]:
                    self.assertGreaterEqual(returned["success_probability"], lo - 1e-15)
                    self.assertLessEqual(returned["success_probability"], hi + 1e-15)
                    self.assertLessEqual(
                        abs(returned["mean_attempts"] - case["trials"]),
                        case["trials_tol"] + 1e-8,
                    )

    def test_physical_endpoint_count_and_false_acceptance(self):
        result = module.analyze(module.CASES[1])
        physical = result["models"]["physical_direct_count"]
        self.assertEqual(result["physical_endpoint_path_count_each"], 30240)
        self.assertAlmostEqual(physical["baseline_probability"], 0.00018, places=16)
        self.assertGreater(physical["true_entangled_fraction_at_midpoint"], 0)
        self.assertGreater(physical["false_acceptance_cost_at_midpoint"], 0)
        # The five-atom target requires both endpoints; accepting only one cannot reach it.
        self.assertIsNone(physical["only_one_endpoint"])

    def test_discrete_common_grids(self):
        result = module.run()
        for row, first, g in [
            (result["shared_physical_click_sets"], 12, 14),
            (result["shared_path_grids"]["physical_direct_count"], 25000, 30240),
            (result["shared_path_grids"]["printed_formula"], 1556, 1710),
        ]:
            self.assertEqual((row["first"], row["denominator"]), (first, g))
            for used, total in zip(row["counts_at_minimum"], row["counts"]):
                self.assertEqual(used * g, total * first)
        self.assertEqual(
            result["shared_physical_click_sets"]["counts_at_minimum"][1], 216
        )
        self.assertLess(
            11 / 14,
            result["common_fraction_intervals_across_both_examples"][
                "physical_direct_count"
            ][0],
        )
        self.assertGreater(
            12 / 14,
            result["common_fraction_intervals_across_both_examples"][
                "physical_direct_count"
            ][0],
        )

    def test_common_fraction_and_integer_grid(self):
        result = module.run()
        for name, common in result[
            "common_fraction_intervals_across_both_examples"
        ].items():
            self.assertIsNotNone(common, name)
            self.assertLessEqual(common[0], common[1])
            for case in result["cases"]:
                model = case["models"][name]
                for entry in model["nearest_integer_record_returns"]:
                    self.assertLessEqual(
                        entry["accepted_records_per_endpoint"],
                        entry["endpoint_record_count"],
                    )
                    self.assertAlmostEqual(
                        entry["common_fraction"],
                        entry["accepted_records_per_endpoint"]
                        / entry["endpoint_record_count"],
                    )
            for probe in result["common_fraction_interval_backsubstitution"][name]:
                self.assertEqual(len(probe["cases"]), 2)
                for row in probe["cases"]:
                    case = next(c for c in result["cases"] if c["n"] == row["n"])
                    self.assertGreaterEqual(
                        row["returned"]["success_probability"],
                        case["joint_interval"][0] - 1e-14,
                    )
                    self.assertLessEqual(
                        row["returned"]["success_probability"],
                        case["joint_interval"][1] + 1e-14,
                    )


if __name__ == "__main__":
    unittest.main()
