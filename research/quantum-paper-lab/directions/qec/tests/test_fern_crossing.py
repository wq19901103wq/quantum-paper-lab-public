import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


QEC = Path(__file__).resolve().parents[1]
SCRIPTS = QEC / "scripts"
sys.path.insert(0, str(SCRIPTS))
import fern_crossing as crossing
import fern_independent as independent
import fern_whaley as whaley


class FernCrossingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = crossing.calculate()
        cls.roots = crossing.archived_roots()

    def test_two_crossings_and_separate_hashing_reference(self):
        rows = self.result["comparisons"]
        self.assertEqual(len(rows), 3)
        self.assertEqual(self.result["crossing_count"], 2)
        self.assertEqual(self.result["crossings_passed"], 2)
        self.assertTrue(self.result["crossing_reproduced"])
        self.assertFalse(rows[0]["counted_as_fig3_crossing"])
        self.assertEqual(rows[0]["role"], "reference_only")
        expected = (11.002786443835952, 11.210741017381547,
                    11.274584341976052)
        for row, value in zip(rows, expected):
            self.assertAlmostEqual(row["calculated_percent"], value, places=11)
            self.assertLessEqual(abs(row["delta_percentage_points"]),
                                 crossing.TOLERANCE_PERCENT)
            self.assertTrue(row["passed"])
        self.assertEqual([r["optimal_length_matches"] for r in rows], [True] * 3)
        self.assertFalse(self.result["paper_reproduced"])
        self.assertFalse(self.result["full_figure_reproduced"])
        self.assertFalse(self.result["table_VI_recomputed"])
        self.assertFalse(self.result["table_IV_recomputed"])

    def test_single_all_1500_and_unrounded_optimum(self):
        scan = self.result["optimality"]["single"]
        optimum = scan["optimum"]
        self.assertEqual(scan["interval"], [1, 1500])
        self.assertEqual(scan["codes_evaluated"], 1500)
        self.assertEqual(optimum["short_codes_evaluated"], 50)
        self.assertEqual(optimum["tail"]["codes_evaluated"], 1450)
        self.assertEqual(optimum["best_n"], 7)
        self.assertEqual(optimum["nearest_other_short_n"], 5)
        self.assertAlmostEqual(optimum["nearest_short_boundary_margin"],
                               optimum["best_boundary"]-optimum["nearest_other_short_boundary"])
        self.assertGreater(optimum["nearest_short_boundary_margin"], 0)
        self.assertGreater(optimum["tail"]["minimum_log_margin"], 0)
        self.assertTrue(math.isfinite(optimum["tail"]["minimum_log_margin"]))
        self.assertAlmostEqual(optimum["best_boundary"], self.roots["single"], places=14)
        self.assertLess(abs(scan["root_residual_bits"]), 2e-13)
        for row in scan["root_sides"]["points"]:
            self.assertEqual((row["n1"], row["n2"]), (7, 1))
        lower, upper = scan["root_sides"]["points"]
        self.assertGreater(lower["boundary_minus_fixed"], 0)
        self.assertLess(upper["boundary_minus_fixed"], 0)

    def test_1500_endpoint_is_stable_on_both_sides(self):
        optimum = self.result["optimality"]["single"]["optimum"]
        endpoint = optimum["tail"]["endpoint_1500"]
        self.assertEqual(endpoint["n"], 1500)
        self.assertGreater(endpoint["log_margin"], 0)
        margins = [endpoint["log_margin"]]
        sides = self.result["optimality"]["single"]["root_sides"]["points"]
        for row in sides:
            tail = crossing.single_tail(row["fixed_p"], row["envelope_boundary"])
            value = tail["endpoint_1500"]["log_margin"]
            self.assertTrue(math.isfinite(value))
            self.assertGreater(value, 0)
            margins.append(value)
        self.assertLess(max(margins) - min(margins), 1e-3)

    def test_concatenated_all_1752_and_outside_row_excluded(self):
        scan = self.result["optimality"]["concatenated"]
        optimum = scan["optimum"]
        self.assertEqual(scan["interval"], {"n1": [1, 8], "n2": [1, 219]})
        self.assertEqual(optimum["codes_evaluated"], 8 * 219)
        self.assertEqual(optimum["strictly_excluded"], 8 * 219 - 1)
        self.assertEqual(optimum["boundary_evaluations"], 1)
        self.assertEqual(optimum["rooted_candidates"], [])
        self.assertGreater(optimum["minimum_exclusion_margin_bits"], 0)
        self.assertEqual((optimum["best_n1"], optimum["best_n2"]), (5, 77))
        old = optimum["out_of_range_table_row"]
        self.assertEqual(old["code"], [7, 221])
        self.assertEqual(old["status"], "excluded_outside_scan")
        self.assertGreater(old["exclusion_margin_bits"], old["series_tail_bound"])
        self.assertFalse(old["used_as_candidate"])
        self.assertFalse(old["root_reused"])
        lower, upper = scan["root_sides"]["points"]
        self.assertEqual((lower["n1"], lower["n2"]), (5, 77))
        self.assertGreater(lower["boundary_minus_fixed"], 0)
        self.assertLess(upper["boundary_minus_fixed"], 0)
        self.assertLess(abs(scan["root_residual_bits"]), 2e-13)

    def test_independent_small_code_sums(self):
        check = self.result["small_scale_cross_check"]
        self.assertEqual(len(check["finite_cases"]), 12)
        self.assertEqual(len(check["single_layer_cases"]), 9)
        self.assertLess(check["max_absolute_difference"], 2e-14)
        for n in range(1, 10):
            self.assertAlmostEqual(
                independent.logical_conditional_entropy(1, n, self.roots["single"]),
                whaley.average_conditional_entropy(n, 1, self.roots["single"]),
                places=12)
        # X/Z interchange leaves the independent diagonal channel invariant.
        _, px, py, pz = whaley.channel_probs(1, self.roots["single"])
        self.assertEqual((px, py, pz), (pz, py, px))

    def test_cli_nested_csv_and_determinism(self):
        with tempfile.TemporaryDirectory(prefix="fern-crossing-test-") as directory:
            output = Path(directory) / "new" / "nested" / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPTS / "fern_crossing.py"),
                 "--output", str(output)], check=True, capture_output=True, text=True)
            self.assertIn('"crossings_passed": 2', completed.stdout)
            raw = output.read_bytes()
            loaded = json.loads(raw)
            self.assertEqual(loaded, self.result)
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 3)
            self.assertEqual([r["counted_as_fig3_crossing"] for r in rows],
                             ["False", "True", "True"])
            for csv_row, json_row in zip(rows, loaded["comparisons"]):
                self.assertEqual(float(csv_row["calculated_percent"]),
                                 json_row["calculated_percent"])
                self.assertEqual(float(csv_row["delta_percentage_points"]),
                                 json_row["delta_percentage_points"])
            second = output.with_name("second.json")
            crossing.write_results(second, loaded)
            self.assertEqual(second.read_bytes(), raw)
            self.assertEqual(second.with_name("comparison.csv").read_bytes(),
                             output.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
