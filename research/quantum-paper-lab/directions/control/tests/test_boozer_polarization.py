import csv
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import boozer_polarization as bp


class PolarizationTests(unittest.TestCase):
    def test_minimax_recovers_exact_nonnegative_weights(self):
        rows = [
            {"na": 1.0, "nb": 0.0, "paper": 2.0},
            {"na": 0.0, "nb": 1.0, "paper": 3.0},
            {"na": 1.0, "nb": 1.0, "paper": 5.0},
        ]
        result = bp.minimax(rows)
        self.assertLess(result["upper_bound"], 1e-10)
        self.assertAlmostEqual(result["a"], 2.0, places=8)
        self.assertAlmostEqual(result["b"], 3.0, places=8)

    def test_impossible_target_has_positive_global_lower_bound(self):
        rows = [
            {"na": 1.0, "nb": 0.0, "paper": 1.0},
            {"na": 0.0, "nb": 1.0, "paper": 1.0},
            {"na": 1.0, "nb": 1.0, "paper": 5.0},
        ]
        result = bp.minimax(rows)
        self.assertAlmostEqual(result["lower_bound"], 1.0, places=8)
        self.assertAlmostEqual(result["upper_bound"], 1.0, places=8)

    def test_real_dataset_produces_all_vertices_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "metrics.json"
            bp.main(output)
            csv_path = output.with_name("comparison.csv")
            with csv_path.open(newline="") as f:
                data = list(csv.DictReader(f))
            self.assertEqual(len(data), 99)
            self.assertEqual(sum(r["panel"] == "12c" for r in data), 51)
            self.assertEqual(sum(r["panel"] == "12d" for r in data), 48)
            self.assertNotIn(b"\r\n", csv_path.read_bytes())


if __name__ == "__main__":
    unittest.main()
