import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_plot_lengths as plot
import smith_rates as rates


class SmithPlotLengthTests(unittest.TestCase):
    def test_interval_cover_is_minimal_and_witnessed(self):
        result = plot.interval_cover([[1, 2], [2, 3], [3, 4]])
        self.assertEqual(result["minimum_count"], 2)
        self.assertEqual(result["lower_bound"], 2)
        self.assertTrue(result["witness_covers_all"])

    def test_nested_intervals(self):
        result = plot.interval_cover([[1, 2, 3, 4], [2], [3]])
        self.assertEqual(result["lower_bound"], 2)
        self.assertEqual(result["minimum_count"], 2)
        with self.assertRaises(ValueError):
            plot.interval_cover([[], [1]])

    def test_discrete_cover_is_exact(self):
        result = plot.interval_cover([[1, 3], [2], [3, 4]])
        self.assertEqual(result["method"], "exact_branch_and_bound")
        self.assertEqual(result["minimum_count"], 2)
        self.assertTrue(result["witness_covers_all"])

    def test_all_vertices_and_both_physical_axis_directions(self):
        result = plot.calculate()
        self.assertEqual(set(result["interpretations"]), set(plot.RATIOS))
        for name, expected in zip(plot.RATIOS, [(766, 510, 10), (348, 247, 1)]):
            data = result["interpretations"][name]
            self.assertEqual(
                (
                    data["explained_vertex_count"],
                    data["uniquely_identifiable_vertex_count"],
                    data["minimum_length_cover"]["lower_bound"],
                ),
                expected,
            )
            self.assertEqual(
                data["minimum_length_cover"]["minimum_count"], expected[-1]
            )
            self.assertEqual(data["vertex_count"], len(rates.paper_coordinates()))
            cover = data["minimum_length_cover"]
            self.assertTrue(cover["witness_covers_all"])
            self.assertLessEqual(cover["minimum_count"], rates.MAX_M)
            self.assertEqual(
                data["explained_vertex_count"] + data["no_allowed_length_vertex_count"],
                data["vertex_count"],
            )

    def test_cli_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "metrics.json"
            plot.write_results(target, plot.calculate())
            loaded = json.loads(target.read_text(encoding="utf-8"))
            with target.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 2 * len(rates.paper_coordinates()))
            self.assertEqual(set(loaded["interpretations"]), set(plot.RATIOS))
            self.assertTrue(
                target.with_name("comparison.csv").read_bytes().endswith(b"\n")
            )
            self.assertNotIn(b"\r\n", target.with_name("comparison.csv").read_bytes())


if __name__ == "__main__":
    unittest.main()
