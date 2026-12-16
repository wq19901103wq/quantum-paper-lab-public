import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_depolarizing as fern
from cat_capacity import two_rate


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "fern_depolarizing.py"


class FernDepolarizingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = fern.calculate()

    def test_supplied_figure_vertices(self):
        vertices = fern.figure_vertices()
        self.assertEqual(len(vertices), 81)
        self.assertEqual(vertices[0], (20, 846))
        self.assertEqual(vertices[-1], (100, 1754))
        self.assertEqual(max(vertices, key=lambda item: item[1]), (52, 4471))
        for outer, y in vertices:
            self.assertAlmostEqual(
                fern.paper_probability(y),
                0.06365 + (y - 800) * 0.00009 / 4000,
                places=16,
            )

    def test_independent_small_code_enumerations(self):
        # smith_smolin uses P(I)=1-p_smith, hence p_smith=3*p here.
        for inner, outer in ((1, 1), (3, 2), (3, 3), (5, 2), (5, 3)):
            for p in (0.0637, 0.19):
                calculated = fern.decomposed_rate(inner, outer, p)
                direct = two_rate(inner, outer, 1 - 3 * p)
                smith = fern.smith_smolin.concatenated_rate(inner, outer, 3 * p)
                self.assertAlmostEqual(calculated, direct, places=13)
                self.assertAlmostEqual(calculated, smith, places=13)

    def test_entropy_chain_rule_and_series_bound(self):
        details = fern.logical_conditional_entropy(5, 20, 0.0637, details=True)
        self.assertEqual(details["entropy"], details["hx"] + details["hz"])
        self.assertGreater(details["hx"], 0)
        self.assertGreater(details["hz"], 0)
        self.assertLessEqual(details["tail_bound"], fern.ENTROPY_TOLERANCE)
        self.assertLess(details["series_terms"], 3000)

    def test_table_v_first_five_rows(self):
        rows = [row for row in self.result["comparisons"] if row["kind"] == "table_V"]
        self.assertEqual(len(rows), 5)
        self.assertEqual(self.result["table_passed"], 4)
        self.assertEqual([row["method"] for row in rows if not row["passed"]], ["1_in_1"])
        expected = (
            6.309654163841033, 6.345202934876309, 6.352047429032809,
            6.362556598576499, 6.3733827300486325,
        )
        for row, (inner, outer, paper_percent, paper_f), calculated in zip(
                rows, fern.TABLE, expected):
            self.assertEqual((row["inner"], row["outer"]), (inner, outer))
            self.assertAlmostEqual(row["calculated_p_percent"], calculated, places=12)
            self.assertEqual(row["table_p_percent"], paper_percent)
            self.assertEqual(row["table_F"], paper_f)
            self.assertEqual(row["tolerance_F"], fern.TABLE_TOLERANCE_FIDELITY)
            self.assertEqual(row["passed"],
                             row["table_p_passed"] and row["table_F_passed"])
            self.assertAlmostEqual(row["calculated_F"], 1 - 3 * row["calculated_p"], places=16)
        self.assertAlmostEqual(rows[0]["delta_F"], 5.5084769079449813e-08, places=14)
        self.assertAlmostEqual(rows[4]["calculated_p"], 0.06373382730048632, places=14)

    def test_complete_figure_and_peak(self):
        rows = [row for row in self.result["comparisons"] if row["kind"] == "figure_2"]
        self.assertEqual(len(rows), 81)
        self.assertEqual([row["outer"] for row in rows], list(range(20, 101)))
        self.assertEqual(self.result["figure_vertices_passed"], 10)
        self.assertEqual([row["outer"] for row in rows if row["passed"]], list(range(91, 101)))
        self.assertEqual(self.result["best_outer"], 51)
        self.assertEqual(max(rows, key=lambda row: row["calculated_p"])["outer"], 51)
        self.assertAlmostEqual(self.result["best_critical_p"], 0.06373382730048632, places=14)
        self.assertAlmostEqual(self.result["max_absolute_figure_delta_p"],
                               2.5703540406374348e-06, places=14)
        self.assertFalse(self.result["paper_reproduced"])

    def test_large_codes_and_plot_order(self):
        checks = self.result["finite_sum_checks"]
        self.assertEqual([x["m"] for x in checks], [20, 25, 51, 52, 91, 100])
        self.assertLess(max(abs(x["at_root"]) for x in checks), 1e-12)
        self.assertGreater(checks[1]["at_figure"], 6e-5)
        self.assertLess(self.result["max_v2_v3_delta"], 2.2e-8)
        rows = {x["outer"]: x for x in self.result["comparisons"] if x["kind"] == "figure_2"}
        self.assertLess(rows[30]["paper_p"], rows[84]["paper_p"])
        self.assertGreater(rows[30]["calculated_p"], rows[84]["calculated_p"])
        self.assertEqual(self.result["comparisons"][0]["paper_F"], fern.TABLE[0][3])

    def test_cross_check_and_no_sampling(self):
        check = self.result["small_scale_cross_check"]
        self.assertEqual(check["case_count"], 14)
        self.assertLess(check["max_absolute_difference_smith_smolin"], 1e-12)
        self.assertLess(check["max_absolute_difference_direct"], 1e-12)
        self.assertEqual(self.result["training_steps"], 0)
        self.assertEqual(self.result["sampling_shots"], 0)
        self.assertEqual(self.result["monte_carlo_rows"], 0)

    def test_cli_nested_output_and_csv_full_precision(self):
        with tempfile.TemporaryDirectory(prefix="fern-depolarizing-test-") as directory:
            output = Path(directory) / "new" / "nested" / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                check=True, capture_output=True, text=True,
            )
            self.assertIn('"best_outer": 51', completed.stdout)
            raw = output.read_bytes()
            loaded = json.loads(raw)
            self.assertEqual(loaded, self.result)
            self.assertEqual(loaded["comparison_count"], 86)
            self.assertEqual(loaded["comparisons_passed"], 14)
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 86)
            for csv_row, json_row in zip(rows, loaded["comparisons"]):
                self.assertEqual(float(csv_row["calculated_p"]), json_row["calculated_p"])
                self.assertEqual(float(csv_row["delta_p"]), json_row["delta_p"])
            # The serializer itself is deterministic, including nested metrics.
            second = output.with_name("second.json")
            fern.write_results(second, loaded)
            self.assertEqual(second.read_bytes(), raw)
            self.assertEqual(second.with_name("comparison.csv").read_bytes(),
                             output.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
