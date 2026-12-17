import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FujiiErrorBarsTests(unittest.TestCase):
    def test_full_archive_recalculation(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import fujii_error_bars as analysis

        result = analysis.summarize()
        self.assertEqual(len(result["points"]), 576)
        self.assertEqual(len(result["curves"]), 192)
        self.assertEqual(result["summaries"]["sd"]["STM"]["readable_points"], 288)
        self.assertEqual(result["summaries"]["sd"]["PC"]["readable_points"], 260)
        self.assertEqual(result["curve_counts"]["sd"]["STM"]["passed"], 29)
        self.assertEqual(result["curve_counts"]["sd"]["PC"]["passed"], 0)
        for row in result["points"]:
            self.assertAlmostEqual(
                row["sem_hypothesis_local_bar"], row["local_sd"] / 20**0.5
            )
            self.assertEqual(row["mean_readable"], row["paper_mean"] is not None)
            if row["mean_readable"]:
                local_var = row["local_sd"] ** 2 / 20
                for mode, den in (("sem_hypothesis", 1), ("sd", 20)):
                    expected = (
                        3 * math.sqrt(local_var + row["paper_bar"] ** 2 / den)
                        + analysis.ALLOWANCE[row["task"]]
                    )
                    self.assertAlmostEqual(row[mode + "_mean3se_limit"], expected)
                self.assertGreaterEqual(
                    row["sem_hypothesis_mean3se_limit"] + 1e-13, row["sd_mean3se_limit"]
                )
        for mode, hits, lines in (
            ("sd", [265, 24], [29, 0]),
            ("sem_hypothesis", [284, 111], [37, 0]),
        ):
            self.assertEqual(
                [
                    result["summaries"][mode][t]["mean_points_within_three_combined_se"]
                    for t in analysis.TASKS
                ],
                hits,
            )
            self.assertEqual(
                [result["curve_counts"][mode][t]["passed"] for t in analysis.TASKS],
                lines,
            )
        a, b = (
            [r["mean_rmse"] for r in result["curves"] if r["mode"] == m]
            for m in ("sd", "sem_hypothesis")
        )
        self.assertEqual(a, b)
        self.assertEqual(result["whole_paper_reproduced"], False)

    def test_cli_writes_lf_csv_and_metrics(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(ROOT / "scripts/fujii_error_bars.py"),
                    "--output",
                    str(out),
                ],
                cwd=ROOT,
                check=True,
            )
            data = json.loads(out.read_text(encoding="utf-8"))
            raw = out.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            with out.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 576)
            self.assertEqual(len(data["points"]), 576)


if __name__ == "__main__":
    unittest.main()
