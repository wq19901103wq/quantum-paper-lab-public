import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_css as f


class FernCssTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = f.evaluate()
        cls.compare = {row["metric"]: row for row in cls.m["comparisons"]}

    def test_unital_axis_and_target(self):
        self.assertEqual(f.g(0.0, 0.5), 0.0)
        self.assertEqual(f.g(1.0, 0.0), 1.0)
        self.assertEqual(f.step(0.0, 0.0), (0.0, 0.0))
        self.assertTrue(self.m["critical_sides"]["all_expected"])
        self.assertEqual(f.step(0.0, 1.0), (0.0, 1.0))
        self.assertEqual(f.outcome(0.0, 0.90)[0], "[0,1]")
        self.assertEqual(f.outcome(0.0, 0.85)[0], "[0,0]")

    def test_fixed_point_and_derivative(self):
        xc = self.m["computed"]["xc"]
        self.assertLess(self.m["computed"]["fixed_point_residual"], 1e-12)
        self.assertAlmostEqual(f.step(xc, 0.0)[0], xc, places=12)
        self.assertEqual(f.step(xc, 0.0)[1], 0.0)
        check = self.m["precision_check"]
        self.assertAlmostEqual(xc, check["xc_closed_form"], places=14)
        self.assertAlmostEqual(self.m["computed"]["k"], check["k_closed_form"], places=14)
        h = 1e-6
        derivative = (f.g(xc + h, 0.0) - f.g(xc - h, 0.0)) / (2.0 * h)
        self.assertLess(abs(derivative - self.m["computed"]["k"]), 5e-7)

    def test_half_unit_comparison_keeps_mismatches(self):
        # The printed values are kept; three computed values miss the half-unit rule.
        self.assertFalse(self.compare["x_c"]["passed"])
        self.assertTrue(self.compare["b_c"]["passed"])
        self.assertTrue(self.compare["theta_c"]["passed"])
        self.assertFalse(self.compare["k"]["passed"])
        self.assertFalse(self.compare["first_order_estimate"]["passed"])
        self.assertEqual(
            self.m["inconsistencies"]["failed_metrics"],
            ["x_c", "k", "first_order_estimate"],
        )
        self.assertAlmostEqual(
            self.m["computed"]["bc"],
            math.cos(self.m["computed"]["theta_c"]),
            places=14,
        )

    def test_estimate_and_bound_are_distinct(self):
        computed = self.m["computed"]
        self.assertAlmostEqual(
            computed["first_order_estimate"],
            63.0 * computed["xc"] ** 3 / (4.0 * computed["k"]),
            places=14,
        )
        bound = self.m["lemma_5_10_context"]
        self.assertEqual(bound["stated_bound"], 512.0)
        self.assertTrue(bound["first_order_estimate_below_bound"])
        self.assertLess(computed["first_order_estimate"], bound["stated_bound"])

    def test_depth_sensitivity_and_sides(self):
        rows = {row["depth"]: row for row in self.m["depth_sensitivity"]["rows"]}
        self.assertFalse(rows[15]["theta_passed"])
        self.assertFalse(rows[25]["theta_passed"])
        self.assertTrue(rows[40]["theta_passed"])
        self.assertTrue(rows[120]["theta_passed"])
        self.assertEqual(rows[240]["theta_c"], rows[120]["theta_c"])
        self.assertEqual(self.m["depth_sensitivity"]["shallowest_passing_depth"], 40)
        self.assertGreater(
            abs(rows[15]["axis_xc_error_from_fixed_root"]), 1e-4
        )
        self.assertLess(
            abs(rows[60]["axis_xc_error_from_fixed_root"]), 1e-12
        )
        for row in self.m["critical_sides"]["rows"]:
            self.assertEqual(row["axis_minus"]["outcome"], "[0,0]")
            self.assertEqual(row["axis_plus"]["outcome"], "[0,1]")
            self.assertEqual(row["boundary_minus"]["outcome"], "[0,1]")
            self.assertEqual(row["boundary_plus"]["outcome"], "[0,0]")

    def test_interior_supplement_is_finite_spot_check(self):
        interior = self.m["interior_supplement"]
        self.assertEqual(interior["points"], 20)
        self.assertTrue(interior["all_converged"])
        self.assertTrue(interior["all_within_unit_disk"])
        self.assertEqual(
            interior["outcomes"], {"[0,0]": 18, "[0,1]": 1, "[1,0]": 1}
        )
        self.assertIn("not a global proof", interior["note"])

    def test_cli_outputs_and_repeatability(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "new" / "nested" / "metrics.json"
            f.run(target)
            first = target.read_bytes(), target.with_name("comparison.csv").read_bytes()
            f.run(target)
            second = target.read_bytes(), target.with_name("comparison.csv").read_bytes()
            self.assertEqual(first, second)
            self.assertNotIn(b"\r", first[1])
            data = json.loads(first[0])
            self.assertEqual(data["budget"]["training"], False)
            self.assertEqual(data["budget"]["sampling"], False)
            self.assertEqual(len(data["comparisons"]), 5)
            with target.with_name("comparison.csv").open(encoding="utf-8") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(
                rows[0],
                ["metric", "paper_value", "actual", "signed_difference", "tolerance", "passed"],
            )
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[1][0], "x_c")
            self.assertEqual(rows[1][-1], "False")


if __name__ == "__main__":
    unittest.main()
