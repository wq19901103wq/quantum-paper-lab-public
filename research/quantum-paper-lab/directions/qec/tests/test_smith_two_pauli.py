import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_two_pauli as smith


class SmithTwoPauliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = smith.calculate()

    def test_protocol_grid_and_physical_rate(self):
        self.assertEqual([row["smith_total_p"] for row in self.result["rows"]],
                         list(smith.P_VALUES))
        for row in self.result["rows"]:
            self.assertEqual(row["physical_qubits"], 370)
            self.assertAlmostEqual(row["fern_single_axis_p"], row["smith_total_p"] / 2)
            self.assertAlmostEqual(row["rate_raw"],
                                   (1-row["logical_entropy_bits"])/370, places=16)
            self.assertEqual(row["rate_clipped"], max(0, row["rate_raw"]))
            self.assertEqual(row["strictly_above_both"],
                             row["raw_strictly_above_zero"] and row["raw_strictly_above_hashing"])

    def test_fine_step_and_short_code_enumeration(self):
        self.assertTrue(self.result["fine_step"]["all_passed"])
        self.assertTrue(self.result["small_code_cross_check"]["passed"])
        self.assertLess(self.result["small_code_cross_check"]["max_absolute_difference"], 2e-12)

    def test_positive_hashing_and_threshold(self):
        rows = {r["smith_total_p"]: r for r in self.result["rows"]}
        self.assertAlmostEqual(rows[smith.BOUNDARY]["hashing_rate"], 0, places=14)
        self.assertGreater(rows[.227091]["hashing_rate"], smith.DELTA)
        self.assertGreater(rows[.227091]["raw_minus_hashing"], smith.DELTA)
        self.assertTrue(rows[.2278]["strictly_above_both"])
        self.assertFalse(rows[.228]["strictly_above_both"])
        self.assertFalse(rows[.22]["strictly_above_both"])

    def test_cli_json_csv(self):
        with tempfile.TemporaryDirectory(prefix="smith-two-pauli-") as temp:
            output = Path(temp) / "metrics.json"
            script = Path(__file__).resolve().parents[1] / "scripts" / "smith_two_pauli.py"
            subprocess.run([sys.executable, "-B", str(script), "--output", str(output)],
                           check=True, capture_output=True, text=True)
            self.assertEqual(json.loads(output.read_text()), self.result)
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 8)
            self.assertEqual(rows[0]["smith_total_p"], "0.22")


if __name__ == "__main__":
    unittest.main()
