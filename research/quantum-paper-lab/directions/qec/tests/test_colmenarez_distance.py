import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/colmenarez_distance.py"
SPEC = importlib.util.spec_from_file_location("colmenarez_distance", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DistanceComparisonTests(unittest.TestCase):
    def test_pair_grid_and_versions_are_separate(self):
        rows = MODULE.close_pairs()
        self.assertGreater(len(rows), 0)
        self.assertEqual({r["version"] for r in rows}, {"preprint_fig5", "journal_s4"})
        keys = {
            (r["version"], r["layout"], r["scheme"], r["index"], r["d_small"])
            for r in rows
        }
        self.assertEqual(len(keys), len(rows))
        for r in rows:
            self.assertEqual(r["d_large"], r["d_small"] + 2)
            self.assertGreater(r["p"], 0)

    def test_repeated_panels(self):
        data = MODULE.read(MODULE.S4)
        self.assertEqual(len(data), 487)
        self.assertEqual(len(MODULE.unique_readings(data)), 362)
        with self.assertRaises(ValueError):
            MODULE.unique_readings([data[0], dict(data[0], journal="0")])

    def test_summary_count_and_difference(self):
        rows = MODULE.close_pairs()
        summary = MODULE.summarize(rows)
        for version, result in summary.items():
            version_rows = [r for r in rows if r["version"] == version]
            self.assertEqual(result["pairs"], len(version_rows))
            self.assertEqual(
                (result["pairs"], result["same_direction"], result["opposite"]),
                (272, 271, 1),
            )
            worst = result["maximum_absolute_log_difference"]
            self.assertEqual(
                (worst["scheme"], worst["index"], worst["d_large"]), ("ME", 5, 11)
            )
            self.assertAlmostEqual(worst["local_ratio"], 151 / 27)
            self.assertEqual(
                result["valid_log_pairs"] + result["invalid_log"], len(version_rows)
            )
            for r in version_rows:
                if r["log_difference"] is not None:
                    self.assertAlmostEqual(
                        r["log_difference"], r["local_log_ratio"] - r["paper_log_ratio"]
                    )


if __name__ == "__main__":
    unittest.main()
