import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from cavity_scale import DETUNINGS_GHZ, analytic, compare, read_main_lines


class CavityScaleTests(unittest.TestCase):
    def make_groups(self, scales):
        return {
            det: [(float(i), scale * analytic(float(i), det))
                  for i in range(95)]
            for det, scale in zip(DETUNINGS_GHZ, scales)
        }

    def test_one_shared_scale_explains_all_synthetic_bands(self):
        result = compare(self.make_groups([1.2] * 4))
        self.assertEqual(result["vertices"], 380)
        self.assertEqual(result["global_within_tolerance_at_witness_scale"], 380)
        lo, hi = result["common_scale_interval_for_all_vertices"]
        self.assertLessEqual(lo, 1.2)
        self.assertGreaterEqual(hi, 1.2)

    def test_incompatible_band_is_identified(self):
        result = compare(self.make_groups([1.2, 1.2, 1.2, 1.5]))
        self.assertIsNone(result["common_scale_interval_for_all_vertices"])
        self.assertLess(result["bands"]["2800"]["within_tolerance_at_global_least_squares_scale"], 95)

    def test_reads_archived_lines_and_rejects_incomplete_input(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "vertices.csv"
            with path.open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["series", "x", "paper"])
                for det in DETUNINGS_GHZ:
                    for i in range(95):
                        writer.writerow([f"3b_line_{det}", i, analytic(i, det)])
            groups = read_main_lines(path)
            self.assertEqual(compare(groups)["global_within_tolerance_at_witness_scale"], 380)
            with self.assertRaises(ValueError):
                compare({det: [(0., 1.)] for det in DETUNINGS_GHZ})


if __name__ == "__main__":
    unittest.main()
