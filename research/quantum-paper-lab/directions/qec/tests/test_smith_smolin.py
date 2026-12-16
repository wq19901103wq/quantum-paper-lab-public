import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_smolin as smith
from cat_capacity import two_rate


class SmithSmolinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = smith.calculate()

    def test_small_scale_against_direct_outer_enumeration(self):
        for inner, outer in ((3, 1), (3, 2), (3, 3), (5, 1), (5, 2), (5, 3)):
            for p in (0.0, 0.07, 0.19, 0.25):
                self.assertAlmostEqual(
                    smith.concatenated_rate(inner, outer, p),
                    two_rate(inner, outer, 1 - p),
                    places=12,
                )

    def test_nonzero_weight_keeps_the_phase_labels(self):
        # With n=3 and outer length one, all three nonzero syndromes have
        # the same representative after choosing the minimum-weight frame.
        _, (a, b, c, d) = smith.cat_flags(3, 0.81)[1]
        grouped = [(m, v) for m, v in smith.fast_flags(3, 1, 0.81) if m == 3]
        self.assertEqual(len(grouped), 1)
        for got, wanted in zip(grouped[0][1], (a, c, b, d)):
            self.assertAlmostEqual(got, wanted, places=15)
        check = self.result["single_five_check"]
        self.assertLess(abs(check["calculated_difference"]), 1e-11)
        self.assertGreater(check["gap_between_pdf_tolerance_intervals"], 0)
        self.assertGreater(check["eps_gap"], 2 * smith.FIGURE_TOLERANCE)

    def test_flags_are_normalized_and_nonnegative(self):
        for inner, outer in ((3, 2), (3, 4), (5, 3)):
            for p in (0.07, 0.19, 0.25):
                flags = list(smith.fast_flags(inner, outer, 1 - p))
                self.assertAlmostEqual(
                    math.fsum(mult * math.fsum(values) for mult, values in flags),
                    1.0,
                    places=12,
                )
                self.assertGreaterEqual(min(v for _, values in flags for v in values), -1e-15)

    def test_all_figure_and_prose_comparisons(self):
        result = self.result
        self.assertEqual(result["figure_vertex_count"], 44)
        self.assertEqual(result["figure_baseline_count"], 3)
        self.assertEqual(result["comparison_count"], 49)
        self.assertEqual(result["comparisons_passed"], 48)
        self.assertFalse(result["paper_reproduced"])
        self.assertLess(result["small_scale_cross_check"]["max_absolute_rate_difference"], 1e-12)
        failed = [row["method"] for row in result["comparisons"] if not row["passed"]]
        self.assertEqual(failed, ["single_5"])
        for row in result["comparisons"]:
            self.assertAlmostEqual(row["delta"], row["calculated"] - row["paper"], places=15)
            self.assertEqual(row["passed"], abs(row["delta"]) <= row["tolerance"])
            expected = smith.TEXT_TOLERANCE if row["kind"] == "text_approximation" else smith.FIGURE_TOLERANCE
            self.assertEqual(row["tolerance"], expected)

    def test_full_family_selection(self):
        families = self.result["families"]
        self.assertEqual(families["3_in_m"]["best_outer"], 19)
        self.assertEqual(families["5_in_m"]["best_outer"], 16)
        self.assertEqual(families["3_in_m"]["scanned_outer"], list(range(1, 29)))
        self.assertEqual(families["5_in_m"]["scanned_outer"], list(range(1, 17)))
        for inner in (3, 5):
            rows = [r for r in self.result["comparisons"]
                    if r["kind"] == "figure_vertex" and r["inner"] == inner]
            best = max(rows, key=lambda r: r["calculated"])
            summary = families[f"{inner}_in_m"]
            self.assertEqual(best["outer"], summary["best_outer"])
            self.assertEqual(best["calculated"], summary["best_critical_p"])

    def test_coordinate_conversion_is_applied_to_supplied_vertices(self):
        for row in self.result["comparisons"]:
            if "figure_y" in row:
                self.assertEqual(row["paper"], smith.paper_probability(row["figure_y"]))
        self.assertEqual(len(smith.Y3), 28)
        self.assertEqual(len(smith.Y5), 16)

    def test_output_files_and_nested_directory(self):
        with tempfile.TemporaryDirectory(prefix="smith-smolin-test-") as directory:
            output = Path(directory) / "new" / "nested" / "metrics.json"
            smith.write_results(output, self.result)
            loaded = json.loads(output.read_text())
            self.assertEqual(loaded["comparison_count"], 49)
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 49)
            self.assertEqual(sum(row["passed"] == "True" for row in rows), 48)
            self.assertEqual([row["method"] for row in rows if row["passed"] == "False"],
                             ["single_5"])


if __name__ == "__main__":
    unittest.main()
