import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_two_pauli as fern
import fern_whaley as fw


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fern_two_pauli.py"


class FernTwoPauliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fern.calculate()

    def test_supplied_figure_vertices_and_clipping(self):
        vertices = fern.figure_vertices()
        self.assertEqual(len(vertices), 50)
        self.assertEqual(vertices[0], (51, 918))
        self.assertEqual(vertices[-1], (100, 2009))
        self.assertEqual(max(vertices, key=lambda item: item[1]), (74, 4458))
        self.assertNotIn(50, dict(vertices))
        clip = self.result["red_clipping_endpoint"]
        self.assertFalse(clip["is_integer_vertex"])
        self.assertAlmostEqual(clip["equivalent_n2"], 50.66793893129771)
        for outer, y in vertices:
            self.assertAlmostEqual(fern.paper_probability(y),
                                   0.113905 + (y - 800) * 1e-8, places=16)

    def test_independent_small_code_enumerations(self):
        check = self.result["small_scale_cross_check"]
        self.assertEqual(check["case_count"], 9)
        self.assertLess(check["max_absolute_difference"], 2e-12)
        self.assertLess(check["max_hx_absolute_difference"], 2e-12)
        self.assertLess(check["max_hz_absolute_difference"], 2e-12)
        for outer in (1, 2, 3):
            fast = fern.logical_residual(outer, 0.1139, details=True)
            direct = fern.finite_entropy(outer, 0.1139)
            self.assertAlmostEqual(fast["entropy"], direct["entropy"], places=12)
            self.assertAlmostEqual(fast["hx"], direct["hx"], places=12)
            self.assertAlmostEqual(fast["hz"], direct["hz"], places=12)

    def test_unit_bias_mass_and_stable_residual(self):
        details = fern.logical_residual(51, 0.1139, details=True)
        self.assertGreater(details["unit_mass"], 0.2)
        self.assertEqual(details["residual"], details["hx"] - details["parity_information"])
        self.assertAlmostEqual(details["entropy"], details["hx"] + details["hz"], places=15)
        self.assertLessEqual(details["series_tail_bound"], fern.ENTROPY_TOLERANCE)
        self.assertLess(details["series_terms"], 1000)
        self.assertLess(details["integral_truncation_bound"], 1e-25)

    def test_table_vii_three_rows(self):
        rows = [row for row in self.result["comparisons"] if row["kind"] == "table_VII"]
        self.assertEqual(self.result["table_passed"], 3)
        self.assertEqual([(r["method"], r["n1"], r["n2"]) for r in rows], [
            ("direct_hashing", 1, 1), ("single_layer_5", 5, 1), ("5_in_74", 5, 74)])
        expected = (11.35460976096741, 11.33392680392768, 11.394252141218232)
        for row, (_, _, _, paper), calculated in zip(rows, fern.TABLE, expected):
            self.assertEqual(row["paper_percent"], paper)
            self.assertAlmostEqual(row["calculated_percent"], calculated, places=12)
            self.assertEqual(row["tolerance_percentage_points"], 5e-9)
            self.assertTrue(row["passed"])
        self.assertAlmostEqual(fw.finite_threshold(5, 2), rows[1]["calculated_percent"], places=13)

    def test_complete_figure_and_unrounded_peak(self):
        rows = [row for row in self.result["comparisons"] if row["kind"] == "figure_4"]
        self.assertEqual([row["n2"] for row in rows], list(range(51, 101)))
        self.assertEqual(self.result["figure_vertices_passed"], 2)
        self.assertEqual([row["n2"] for row in rows if row["passed"]], [99, 100])
        self.assertEqual(self.result["best_n2"], 74)
        self.assertEqual(max(rows, key=lambda row: row["calculated_p"])["n2"], 74)
        self.assertAlmostEqual(self.result["best_critical_p"], 0.11394252141218231, places=15)
        self.assertAlmostEqual(self.result["max_absolute_figure_delta_p"],
                               2.6629017261387e-06, places=15)
        self.assertTrue(all(abs(row["root_details"]["residual"]) < 2e-12 for row in rows))
        self.assertFalse(self.result["scope_reproduced"])
        self.assertFalse(self.result["paper_reproduced"])

    def test_n50_only_checks_figure_location(self):
        extra = self.result["n2_50"]
        self.assertTrue(extra["excluded_from_comparison_and_selection"])
        self.assertAlmostEqual(extra["calculated_p"], 0.11390534034269834, places=15)
        self.assertAlmostEqual(extra["implied_figure_y"], 834.0342698329513)
        self.assertFalse(extra["outside_figure"])
        self.assertNotIn(50, [row["n2"] for row in self.result["comparisons"]
                              if row["kind"] == "figure_4"])

    def test_step_cutoff_sensitivity_and_no_sampling(self):
        sensitivity = self.result["integration_sensitivity"]
        self.assertEqual([row["n2"] for row in sensitivity], [1, 50, 51, 74, 100])
        self.assertTrue(all(row["passed"] for row in sensitivity))
        self.assertLess(max(row["absolute_entropy_difference"] for row in sensitivity), 2e-12)
        self.assertEqual(self.result["training_steps"], 0)
        self.assertEqual(self.result["sampling_shots"], 0)
        self.assertEqual(self.result["monte_carlo_rows"], 0)

    def test_cli_nested_output_and_csv_full_precision(self):
        with tempfile.TemporaryDirectory(prefix="fern-two-pauli-test-") as directory:
            output = Path(directory) / "new" / "nested" / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                check=True, capture_output=True, text=True)
            self.assertIn('"best_n2": 74', completed.stdout)
            raw = output.read_bytes()
            loaded = json.loads(raw)
            self.assertEqual(loaded, self.result)
            self.assertEqual(loaded["comparison_count"], 53)
            self.assertEqual(loaded["comparisons_passed"], 5)
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 53)
            for csv_row, json_row in zip(rows, loaded["comparisons"]):
                self.assertEqual(float(csv_row["calculated_p"]), json_row["calculated_p"])
                self.assertEqual(float(csv_row["delta_p"]), json_row["delta_p"])
            second = output.with_name("second.json")
            fern.write_results(second, loaded)
            self.assertEqual(second.read_bytes(), raw)
            self.assertEqual(second.with_name("comparison.csv").read_bytes(),
                             output.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
