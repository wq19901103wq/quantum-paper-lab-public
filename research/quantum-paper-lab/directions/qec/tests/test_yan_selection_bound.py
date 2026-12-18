import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yan_selection_bound as subject


class SelectionBoundTests(unittest.TestCase):
    def test_all_histories_are_complete_integer_series(self):
        for distance in (3, 5):
            curves = subject.load_histories(distance)
            self.assertEqual([len(x) for x in curves], [100, 100, 100])
            self.assertTrue(all(type(n) is int for row in curves for n in row))

    def test_independent_exhaustive_summary_and_fixed_mwpm(self):
        d3, d5 = subject.analyze(3), subject.analyze(5)
        self.assertEqual(d3["epoch_triples"], 1_000_000)
        self.assertEqual(d3["feasible_mean"], 399599)
        self.assertEqual(d3["feasible_mean_and_ranges"], 0)
        self.assertEqual(d5["feasible_mean"], 0)
        self.assertEqual(d5["feasible_mean_and_ranges"], 0)
        self.assertEqual((d3["mwpm"]["errors"], d5["mwpm"]["errors"]), (835, 679))
        self.assertEqual(
            (
                d3["minimum_error_count_changes_lower_bound"],
                d5["minimum_error_count_changes_lower_bound"],
            ),
            (171, 1557),
        )

    def test_cli_writes_lf_csv(self):
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(subject.ROOT / "scripts/yan_selection_bound.py"),
                    "--output",
                    str(out),
                ],
                check=True,
            )
            self.assertTrue(out.is_file())
            csv = out.with_name("comparison.csv").read_bytes()
            self.assertIn(b"\n", csv)
            self.assertNotIn(b"\r\n", csv)


if __name__ == "__main__":
    unittest.main()
