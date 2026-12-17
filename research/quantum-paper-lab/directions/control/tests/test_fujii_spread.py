import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fujii_spread as spread


class SpreadTests(unittest.TestCase):
    def test_archived_data_and_missing_points(self):
        result = spread.summarize(spread.TRIALS, spread.REFERENCE)
        self.assertEqual(len(result["points"]), 576)
        self.assertEqual(
            result["rmse_lower_bound"]["necessarily_failing_curve_count"], 55
        )
        self.assertAlmostEqual(
            result["sd_summary"]["sample_sd_rmse"], 0.92260, places=5
        )
        for r in result["points"]:
            self.assertAlmostEqual(
                r["local_population_sd"], r["local_sample_sd"] * (19 / 20) ** 0.5
            )
        self.assertEqual(result["paper_readable_mean_and_sd_points"], 548)
        self.assertEqual(result["missing_mean_and_sd_points"], 28)
        self.assertEqual(len(result["rmse_lower_bound"]["curves"]), 96)
        self.assertEqual(
            result["mean_comparison"]["previous_pass_counts_unchanged"]["STM"],
            "265/288",
        )
        self.assertEqual(
            result["mean_comparison"]["previous_pass_counts_unchanged"]["PC"], "24/260"
        )
        self.assertTrue(result["sd_summary"]["no_sd_tolerance_declared"])
        self.assertTrue(
            all(
                r["paper_mean"] is None and r["paper_sd"] is None
                for r in result["points"]
                if not r["paper_readable"]
            )
        )
        self.assertTrue(
            all(
                c["mean_rmse_best_case_lower_bound"] <= c["mean_rmse_observed"]
                for c in result["rmse_lower_bound"]["curves"]
                if c["mean_rmse_observed"] is not None
            )
        )

    def test_cli_writes_lf_csv_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            with patch.object(sys, "argv", ["fujii_spread.py", "--output", str(out)]):
                spread.main()
            with out.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 576)
            self.assertNotIn(b"\r\n", out.with_name("comparison.csv").read_bytes())
            self.assertEqual(
                len(json.loads(out.read_text(encoding="utf-8"))["points"]), 576
            )


if __name__ == "__main__":
    unittest.main()
