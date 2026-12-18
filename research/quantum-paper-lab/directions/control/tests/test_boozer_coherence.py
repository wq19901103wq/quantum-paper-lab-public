import csv
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import boozer_coherence as bc


class CoherenceTests(unittest.TestCase):
    def test_full_coherence_can_hit_intermediate_target_for_all_w(self):
        row = {"na": 1.0, "nb": 1.0, "paper": 1.0}
        self.assertEqual(bc.point_intervals(row), [(0.0, float("inf"))])

    def test_incompatible_point_has_empty_intervals(self):
        self.assertEqual(bc.point_intervals({"na": 1.0, "nb": 1.0, "paper": 3.0}), [])

    def test_zero_coherence_reduces_to_weighted_polarizations(self):
        self.assertEqual(
            bc.point_intervals({"na": 1.0, "nb": 0.0, "paper": 0.5}, 0.0), [(1.0, 1.0)]
        )

    def test_tangent_feasibility_keeps_singleton(self):
        self.assertEqual(bc.quadratic_intervals(1.0, -2.0, 1.0, "le"), [(1.0, 1.0)])

    def test_isolated_polarization_endpoint(self):
        row = dict(na=0.0, nb=1.0, paper=0.0)
        self.assertEqual(bc.intervals_to_w(bc.point_intervals(row, 0.0)), [[1.0, 1.0]])

    def test_dataset_outputs_all_rows_and_lf(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "metrics.json"
            bc.main(out)
            with out.with_name("comparison.csv").open(newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 99)
            self.assertNotIn(b"\r\n", out.with_name("comparison.csv").read_bytes())
            self.assertIn("equal_weight_min_normalized_coherence", rows[0])


if __name__ == "__main__":
    unittest.main()
