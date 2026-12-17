import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_best_rate as model


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "smith_best_rate.py"


class SmithBestRateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = model.calculate()

    def test_fixed_model_and_complete_signed_scan(self):
        result = self.result
        self.assertEqual(result["total_error_probability"], 0.227091)
        self.assertAlmostEqual(result["channel"]["pI"], 0.772909, places=15)
        self.assertEqual(
            (result["channel"]["pX"], result["channel"]["pY"], result["channel"]["pZ"]),
            (0.1135455, 0.0, 0.1135455),
        )
        rows = result["comparisons"]
        self.assertEqual([row["outer_length"] for row in rows], list(range(1, 101)))
        self.assertTrue(any(row["rate_per_physical_qubit"] < 0 for row in rows))
        self.assertEqual(result["hashing_rate"], model.hashing_rate(0.227091))

    def test_first_crossing_predecessor_and_peak(self):
        rows = self.result["comparisons"]
        crossing = self.result["first_length_exceeding_hashing_and_positive"]
        self.assertIsNotNone(crossing)
        self.assertFalse(rows[crossing - 2]["exceeds_both"])
        self.assertTrue(rows[crossing - 1]["exceeds_both"])
        peak = max(rows, key=lambda row: row["rate_per_physical_qubit"])
        self.assertEqual(peak["outer_length"], self.result["peak_outer_length"])
        self.assertEqual(peak["rate_per_physical_qubit"], self.result["peak_rate"])
        self.assertTrue(self.result["precision_passed"])
        self.assertIn(
            peak["outer_length"], self.result["closest_boundary_outer_lengths"]
        )

    def test_hashing_boundary_and_precision(self):
        boundary = self.result["hashing_boundary_scan"]
        self.assertAlmostEqual(boundary["hashing_rate"], 0, places=14)
        self.assertEqual(len(boundary["comparisons"]), 100)
        for data in (self.result, boundary):
            self.assertTrue(data["precision_passed"])
            rows = data["comparisons"]
            for pos in (
                data["peak_outer_length"],
                min(data["excess_outer_lengths"]),
                max(data["excess_outer_lengths"]),
            ):
                self.assertIn(pos, data["closest_boundary_outer_lengths"])
            self.assertTrue(
                all(
                    x["fine_exceeds_both"]
                    == rows[x["outer_length"] - 1]["exceeds_both"]
                    for x in data["integration_precision"]
                )
            )
        self.assertEqual(self.result["excess_outer_lengths"], list(range(14, 82)))
        self.assertEqual(self.result["peak_outer_length"], 27)

    def test_output_json_csv_and_lf(self):
        with tempfile.TemporaryDirectory(prefix="smith-best-rate-") as directory:
            output = Path(directory) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                check=True,
                capture_output=True,
                text=True,
            )
            loaded = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(loaded, self.result)
            raw = output.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            with output.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 200)
            self.assertEqual(int(rows[0]["outer_length"]), 1)
            self.assertEqual(int(rows[-1]["outer_length"]), 100)


if __name__ == "__main__":
    unittest.main()
