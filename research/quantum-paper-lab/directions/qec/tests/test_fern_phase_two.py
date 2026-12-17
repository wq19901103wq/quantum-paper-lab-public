import csv
import importlib.util
import pathlib
import unittest

DIRECTION = pathlib.Path(__file__).parents[1]
SCRIPT = DIRECTION / "scripts" / "fern_phase_two.py"
SPEC = importlib.util.spec_from_file_location("fern_phase_two", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FernPhaseTwoTests(unittest.TestCase):
    def test_endpoints_and_midpoint(self):
        self.assertEqual(MODULE.axis_entropy(0.0), 0.0)
        self.assertAlmostEqual(MODULE.axis_entropy(0.5), 1.0, places=14)

    def test_two_level_root_matches_archived_comparison(self):
        expected = None
        archive = DIRECTION / "results/fern-steane-bits-20261217/comparison.csv"
        with archive.open(newline="") as stream:
            for row in csv.DictReader(stream):
                if row["level"] == "2":
                    expected = float(row["calculated_percent"])
                    break
        self.assertIsNotNone(expected)
        actual_percent = 100.0 * MODULE.root()
        self.assertLessEqual(abs(actual_percent - expected), 5e-9)
        self.assertLessEqual(abs(actual_percent - 10.95683308),
                             5e-9)
        self.assertAlmostEqual(MODULE.axis_entropy(actual_percent/100), 0.5, places=13)


if __name__ == "__main__":
    unittest.main()
