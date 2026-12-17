import csv
import json
from pathlib import Path
import sys
import unittest

QEC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC / "scripts"))
import fern_two_tail as tail
import fern_two_pauli as base


RESULTS = QEC / "results" / "fern-two-tail-20261218"
METRICS = RESULTS / "metrics.json"
CSV = RESULTS / "comparison.csv"


class FernTwoTailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with METRICS.open(encoding="utf-8") as stream:
            cls.result = json.load(stream)

    def test_full_requested_integer_range_and_winner(self):
        result = self.result
        roots = result["roots"]
        self.assertEqual(result["scan_range"], [1, 512])
        self.assertEqual(len(roots), 512)
        self.assertEqual([row["n2"] for row in roots], list(range(1, 513)))
        self.assertTrue(result["all_root_residuals_passed"])
        self.assertLessEqual(
            result["max_absolute_root_residual_bits"], tail.RESIDUAL_LIMIT
        )
        maximum = max(row["p"] for row in roots)
        self.assertEqual(result["winner_p"], maximum)
        self.assertEqual(
            result["winner_n2"], [row["n2"] for row in roots if row["p"] == maximum]
        )
        self.assertEqual(result["winner_n2"], [74])
        self.assertTrue(result["table_rows_within_tolerance"])
        for r in roots:
            if r["n2"] != 74:
                self.assertGreater(
                    r["residual_at_best_bits"] - r["series_tail_at_best_bits"],
                    tail.RESIDUAL_LIMIT,
                )
        self.assertFalse(result["paper_reproduced"])
        self.assertFalse(result["scope_reproduced"])

    def test_73_to_75_and_all_suspicious_roots_are_refined(self):
        candidates = self.result["candidate_roots"]
        ns = {row["n2"] for row in candidates}
        self.assertTrue({73, 74, 75}.issubset(ns))
        self.assertEqual(ns, set(self.result["suspect_candidate_n2"]))
        checks = {row["n2"]: row for row in self.result["integration_sensitivity"]}
        self.assertTrue(ns.issubset(checks))
        self.assertTrue(all(row["passed"] for row in checks.values()))
        self.assertLessEqual(
            max(row["absolute_difference_bits"] for row in checks.values()),
            base.SENSITIVITY_LIMIT,
        )

    def test_table_vii_row_is_kept_separate(self):
        row = self.result["table_VII_5_in_74"]
        self.assertEqual(row["kind"], "table_VII")
        self.assertEqual(row["paper_percent"], 11.39425214)
        self.assertAlmostEqual(row["calculated_percent"], 11.394252141218232, places=12)
        self.assertAlmostEqual(
            row["delta_percentage_points"],
            row["calculated_percent"] - row["paper_percent"],
            places=15,
        )
        self.assertEqual(row["tolerance_percentage_points"], 5e-9)
        self.assertTrue(row["passed"])
        for n in (73, 74, 75):
            root = self.result["roots"][n - 1]
            self.assertAlmostEqual(
                tail.stable_residual(n, root["p"]), 0, delta=tail.RESIDUAL_LIMIT
            )
            self.assertAlmostEqual(
                base.logical_residual(n, self.result["winner_p"]),
                root["residual_at_best_bits"],
                delta=tail.RESIDUAL_LIMIT,
            )

    def test_all_root_residuals_and_series_error_bounds(self):
        for row in self.result["roots"]:
            self.assertTrue(row["residual_passed"], row["n2"])
            self.assertLessEqual(abs(row["logical_residual_bits"]), tail.RESIDUAL_LIMIT)
            self.assertLessEqual(row["series_tail_bound_bits"], base.ENTROPY_TOLERANCE)
        check = self.result["small_code_finite_entropy_cross_check"]
        self.assertEqual(check["case_count"], 9)
        self.assertLessEqual(check["max_absolute_difference"], tail.RESIDUAL_LIMIT)

    def test_csv_is_lf_and_contains_all_comparisons(self):
        raw = CSV.read_bytes()
        self.assertNotIn(b"\r", raw)
        with CSV.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), self.result["comparisons_count"])
        self.assertEqual(len(rows), 515)
        self.assertEqual(sum(row["kind"] == "table_VII" for row in rows), 3)
        self.assertEqual(sum(row["kind"] == "outer_length_scan" for row in rows), 512)
        self.assertEqual(rows[3]["n2"], "1")
        self.assertEqual(rows[-1]["n2"], "512")


if __name__ == "__main__":
    unittest.main()
