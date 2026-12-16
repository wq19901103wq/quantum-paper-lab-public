import csv
from decimal import Decimal
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_row as f


class FernRowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = f.evaluate()
        cls.grid = {round(row["epsilon"] * 1000): row for row in cls.m["grid_records"]}

    def test_map_has_four_cyclic_outputs_and_signed_terms(self):
        self.assertEqual(f.step((0.0, 0.0, 0.0, 0.0)), (0.0, 0.0, 0.0, 0.0))
        self.assertEqual(f.step((0.0, 1.0, 0.0, 0.0)), (0.0, 1.0, 0.0, 0.0))
        self.assertAlmostEqual(f.g(0.5, 0.25, 0.0, 0.0), 0.2103271484375, places=15)
        # At a=b=c=d=x, the three seventh-power coefficients combine to +15.
        self.assertAlmostEqual(f.g(0.1, 0.1, 0.1, 0.1), 0.0017515, places=15)

    def test_xy_sign_and_single_row_boundary(self):
        self.assertEqual(f.step((0, 0, 1, 0)), (0, 0, -1, 0))
        row = (0.5, 0.25, 0.25, 0.25)
        self.assertLess(f.step(row)[2], 0)
        self.assertEqual(f.step(row), tuple(map(float, f.decimal_step(tuple(map(Decimal, row))))))
        self.assertTrue(f.necessary_conditions((0.5, 0.5, 0, 0))["xi_xx_xy_xz_satisfied"])
        counterexample = f.necessary_conditions((0.6, 0.8, 0, 0))
        self.assertTrue(counterexample["eq21_satisfied"])
        self.assertFalse(counterexample["xi_xx_xy_xz_satisfied"])

    def test_untruncated_root_and_main_iteration(self):
        xc = self.m["xc"]
        self.assertAlmostEqual(xc, math.sqrt((math.sqrt(57.0) - 3.0) / 6.0), places=14)
        self.assertNotEqual(xc, f.PRINTED_XC)
        main = self.m["main"]["iteration_120"]
        self.assertEqual(main["initial"], [xc + 7.0 * 0.3**4, 0.3, 0.3, 0.3])
        self.assertTrue(main["converged"])
        self.assertEqual(main["first_round"], 14)
        self.assertLessEqual(main["max_abs_error"], 1e-12)
        recheck = self.m["main"]["iteration_240"]
        self.assertEqual(recheck["max_levels"], 240)
        self.assertEqual(recheck["levels_run"], 240)
        self.assertLessEqual(recheck["max_abs_error"], 1e-12)
        self.assertEqual(recheck["first_round"], 14)
        self.assertTrue(self.m["main"]["mathematical_passed"])

    def test_main_physical_failure_does_not_change_math(self):
        main = self.m["main"]
        conditions = main["iteration_120"]["initial_necessary_conditions"]
        self.assertFalse(conditions["eq21_satisfied"])
        self.assertFalse(conditions["xi_xx_xy_xz_satisfied"])
        self.assertAlmostEqual(conditions["eq21_lhs"], 1.1302702021310627, places=15)
        self.assertAlmostEqual(conditions["xi_xx_xy_xz_lhs"], 1.447122763604621, places=15)
        self.assertFalse(main["initial_valid_quantum_channel"])
        self.assertTrue(main["mathematical_passed"])
        self.assertFalse(self.m["model"]["normalization"])

    def test_full_grid_boundaries_and_first_rounds(self):
        summary = self.m["grid_summary"]
        self.assertEqual(len(self.grid), 300)
        self.assertTrue(summary["all_converged_120"])
        self.assertTrue(summary["all_converged_240"])
        self.assertTrue(summary["all_rechecks_match"])
        self.assertEqual(self.grid[1]["first_round_120"], 54)
        self.assertEqual(self.grid[300]["first_round_120"], 14)
        self.assertEqual(summary["max_first_round_120"], 54)
        self.assertTrue(self.grid[252]["eq21_satisfied"])
        self.assertFalse(self.grid[253]["eq21_satisfied"])
        self.assertTrue(self.grid[74]["xi_xx_xy_xz_satisfied"])
        self.assertFalse(self.grid[75]["xi_xx_xy_xz_satisfied"])
        self.assertEqual(summary["eq21_satisfied_count"], 252)
        self.assertEqual(summary["xi_xx_xy_xz_satisfied_count"], 74)
        self.assertEqual(summary["both_conditions_satisfied_count"], 74)
        self.assertEqual(
            summary["mathematically_converged_but_failing_a_necessary_condition_count"], 226
        )

    def test_decimal_cross_checks_are_independent_and_match(self):
        check = self.m["decimal_cross_checks"]
        self.assertEqual(check["precision_digits"], 70)
        self.assertEqual(check["selected_grid_indices"], [1, 74, 75, 252, 253, 300])
        self.assertTrue(check["all_match"])
        self.assertLess(Decimal(check["xc_abs_float_decimal_difference"]), Decimal("2e-16"))
        for case in check["cases"]:
            self.assertTrue(case["matches_float"])
            self.assertTrue(case["converged_120"])
            self.assertLess(Decimal(case["max_abs_float_decimal_difference"]), Decimal("1e-12"))
            index = round(Decimal(case["epsilon"]) * 1000)
            self.assertEqual(case["first_round_120"], self.grid[index]["first_round_120"])

    def test_csv_keeps_primary_and_diagnostic_separate(self):
        primary = [row for row in self.m["comparisons"] if row["role"] == "primary"]
        diagnostic = [row for row in self.m["comparisons"] if row["role"] == "diagnostic"]
        self.assertEqual(len(primary), 4)
        self.assertTrue(all(row["passed"] for row in primary))
        self.assertEqual(len(diagnostic), 1)
        self.assertIsNone(diagnostic[0]["passed"])
        self.assertAlmostEqual(diagnostic[0]["signed_difference"], 5.213339581e-7, places=15)

    def test_cli_outputs_and_repeatability(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "fern_row.py"
        with tempfile.TemporaryDirectory(prefix="fern-row-test-") as directory:
            target = Path(directory) / "new" / "nested" / "metrics.json"
            command = [sys.executable, "-B", str(script), "--output", str(target)]
            subprocess.run(command, check=True, capture_output=True, text=True)
            first = target.read_bytes(), target.with_name("comparison.csv").read_bytes()
            subprocess.run(command, check=True, capture_output=True, text=True)
            second = target.read_bytes(), target.with_name("comparison.csv").read_bytes()
            self.assertEqual(first, second)
            self.assertNotIn(b"\r", first[1])
            data = json.loads(first[0])
            self.assertEqual(len(data["grid_records"]), 300)
            self.assertTrue(data["mathematical_example_reproduced"])
            self.assertFalse(data["paper_reproduced"])
            with target.with_name("comparison.csv").open(encoding="utf-8") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(
                rows[0],
                ["role", "metric", "paper_value", "actual", "signed_difference", "tolerance", "passed"],
            )
            self.assertEqual(len(rows), 6)
            self.assertEqual([row[-1] for row in rows[1:5]], ["True"] * 4)
            self.assertEqual(rows[5][-2:], ["", ""])


if __name__ == "__main__":
    unittest.main()
