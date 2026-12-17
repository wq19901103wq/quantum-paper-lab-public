import math
import unittest

from scripts.duan_duration import (
    CASES,
    detector_probability,
    optimize_pulses,
    paper_probability,
    run,
    waiting_quantile,
)


class DuanDurationTests(unittest.TestCase):
    def test_reproduces_paper_probabilities_and_local_count(self):
        self.assertEqual(waiting_quantile(1.0, 0.95), 1)
        self.assertAlmostEqual(paper_probability(10, 50, 0.70), 0.017709210655219715)
        self.assertAlmostEqual(detector_probability(10, 50, 0.70), 0.017722807525690783)
        self.assertAlmostEqual(paper_probability(5, 10, 0.20), 0.00017442)
        self.assertAlmostEqual(detector_probability(5, 10, 0.20), 0.00018)

    def test_printed_tolerances(self):
        first, second = run()["cases"]
        for model in first["models"].values():
            self.assertLessEqual(
                abs(model["delta_probability_from_paper_print"]), 0.0005
            )
        for model in second["models"].values():
            self.assertGreater(
                abs(model["delta_probability_from_paper_print"]), 0.000005
            )
        self.assertLessEqual(
            abs(first["paper_formula_delta_mean_attempts_from_print"]), 0.5
        )
        self.assertGreater(
            abs(second["paper_formula_delta_mean_attempts_from_print"]), 50
        )

    def test_geometric_quantile_is_minimal_integer(self):
        for p in (0.017709210655219715, 0.00017442):
            for q in (0.5, 0.9, 0.95):
                k = waiting_quantile(p, q)
                self.assertGreaterEqual(-math.expm1(k * math.log1p(-p)), q)
                self.assertLess(-math.expm1((k - 1) * math.log1p(-p)), q)

    def test_quantile_known_values(self):
        self.assertEqual(waiting_quantile(0.5, 0.5), 1)
        self.assertEqual(waiting_quantile(0.5, 0.9), 4)

    def test_optimization_matches_finite_brute_force(self):
        for case in CASES:
            result = optimize_pulses(case["n"], case["eta"])
            costs = [
                (m / paper_probability(case["n"], m, case["eta"]), m)
                for m in range((case["n"] + 1) // 2, result["search_stopped_at_m"] + 1)
            ]
            min_cost, min_m = min(costs)
            self.assertEqual(result["m"], min_m)
            self.assertAlmostEqual(result["expected_pulses"], min_cost)
            self.assertGreaterEqual(
                result["stopping_lower_bound_expected_pulses"], min_cost
            )

    def test_run_has_both_models_and_quantiles(self):
        result = run()
        self.assertEqual(len(result["cases"]), 2)
        for case in result["cases"]:
            self.assertEqual(
                set(case["models"]), {"paper_formula", "threshold_detector_path_count"}
            )
            self.assertEqual(
                set(case["models"]["paper_formula"]["waiting_attempt_quantiles"]),
                {"50", "90", "95"},
            )
            self.assertGreaterEqual(
                case["models"]["paper_formula"][
                    "probability_at_least_one_success_by_paper_mean_attempts"
                ],
                0,
            )


if __name__ == "__main__":
    unittest.main()
