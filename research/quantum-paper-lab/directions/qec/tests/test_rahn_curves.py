"""Independent equation, threshold, full-grid and rejection tests for Rahn curves."""

import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rahn_curves as rahn


class MappingTests(unittest.TestCase):
    def test_nonsymmetric_bit_flip_equation(self):
        x, y, z = 0.2, 0.3, 0.4
        expected = (
            x * x * x,
            (3 * x * x * y - y * y * y) / 2,
            (3 * z - z * z * z) / 2,
        )
        for actual, wanted in zip(rahn.bit_flip((x, y, z)), expected):
            self.assertAlmostEqual(actual, wanted, places=15)

    def test_nonsymmetric_shor_is_pf_after_bf(self):
        x, y, z = 0.2, 0.3, 0.4
        bx = x * x * x
        by = (3 * x * x * y - y * y * y) / 2
        bz = (3 * z - z * z * z) / 2
        expected = (
            (3 * bx - bx * bx * bx) / 2,
            (3 * bz * bz * by - by * by * by) / 2,
            bz * bz * bz,
        )
        for actual, wanted in zip(rahn.shor((x, y, z)), expected):
            self.assertAlmostEqual(actual, wanted, places=15)

    def test_symmetric_components(self):
        u = 0.8
        bf = rahn.bit_flip((u, u, u))
        self.assertAlmostEqual(bf[0], bf[1], places=15)
        self.assertEqual(bf[0], u**3)
        self.assertEqual(bf[2], 1.5 * u - 0.5 * u**3)
        b = 1.5 * u - 0.5 * u**3
        expected = (
            1.5 * u**3 - 0.5 * u**9,
            1.5 * b**2 * u**3 - 0.5 * u**9,
            b**3,
        )
        for actual, wanted in zip(rahn.shor((u, u, u)), expected):
            self.assertAlmostEqual(actual, wanted, places=15)
        self.assertEqual(rahn.z_map(u), expected[2])

    def test_unstable_fixed_point_and_iteration_directions(self):
        self.assertEqual(rahn.z_map(0), 0)
        self.assertEqual(rahn.z_map(1), 1)
        self.assertLess(rahn.z_map(0.7), 0.7)
        self.assertGreater(rahn.z_map(0.8), 0.8)
        low, high = 0.7, 0.8
        for _ in range(12):
            low = (1.5 * low - 0.5 * low**3) ** 3
            high = (1.5 * high - 0.5 * high**3) ** 3
        self.assertLess(low, 1e-12)
        self.assertGreater(high, 1 - 1e-12)
        # The Shor X map has a distinct crossing: P(x)<x at 0.8, >x at 0.95.
        self.assertLess(rahn.shor((0.8,) * 3)[0], 0.8)
        self.assertGreater(rahn.shor((0.95,) * 3)[0], 0.95)


class FullComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = rahn.compare()
        cls.by_point = {(r["figure"], r["curve"], r["index"]): r for r in cls.rows}

    def test_every_original_point_and_per_curve_summary(self):
        self.assertEqual(len(self.rows), 16414)
        self.assertEqual(self.metrics["point_count"], 16414)
        self.assertEqual(self.metrics["passed_points"], 16414)
        self.assertEqual(self.metrics["failed_points"], 0)
        self.assertTrue(self.metrics["figures_reproduced"])
        self.assertEqual(self.metrics["training_steps"], 0)
        self.assertEqual(self.metrics["random_samples"], 0)
        self.assertEqual(self.metrics["removed_points"], 0)
        self.assertEqual(len(self.metrics["curves"]), 14)
        for summary in self.metrics["curves"]:
            expected = 1001 if summary["figure"] == 6 else 1201
            self.assertEqual(summary["points"], expected)
            self.assertEqual(summary["passed_points"], expected)
            self.assertEqual(summary["failed_points"], 0)
            worst = self.by_point[
                (summary["figure"], summary["curve"], summary["worst"]["index"])
            ]
            self.assertEqual(summary["max_abs_delta"], abs(worst["delta"]))
            self.assertLessEqual(summary["max_abs_delta"], summary["tolerance"])

    def test_direct_precision_and_signed_deltas(self):
        for row in self.rows:
            self.assertEqual(row["delta"], row["calculated"] - row["paper"])
            self.assertEqual(row["passed"], abs(row["delta"]) <= row["tolerance"])
            self.assertEqual(row["paper"], (4615 - row["raw_y"]) / rahn.height(row["figure"]))

        row = self.by_point[(3, "xy", 600)]
        self.assertEqual(row["calculated"], math.exp(-0.6) ** 3)
        row = self.by_point[(4, "y", 600)]
        u = math.exp(-0.6)
        b = 1.5 * u - 0.5 * u**3
        self.assertEqual(row["calculated"], 1.5 * b**2 * u**3 - 0.5 * u**9)
        row = self.by_point[(5, "z4", 600)]
        expected = u
        for _ in range(4):
            expected = (1.5 * expected - 0.5 * expected**3) ** 3
        self.assertEqual(row["calculated"], expected)
        row = self.by_point[(6, "R", 600)]
        self.assertEqual(row["input"], 0.6)
        self.assertEqual(row["calculated"], (1.5 * 0.6 - 0.5 * 0.6**3) ** 3)
        self.assertEqual(row["tolerance"], 12 / 4226)

    def test_complete_csv_round_trip_and_compact_json(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "metrics.json"
            rahn.write_results(output, self.metrics, self.rows)
            with output.with_name("comparison.csv").open(newline="", encoding="utf-8") as stream:
                reader = csv.DictReader(stream)
                written = list(reader)
            self.assertEqual(len(written), len(self.rows))
            self.assertEqual(
                reader.fieldnames,
                list(rahn.CSV_FIELDS),
            )
            for actual, expected in zip(written, self.rows):
                self.assertEqual(int(actual["figure"]), expected["figure"])
                self.assertEqual(actual["curve"], expected["curve"])
                self.assertEqual(int(actual["index"]), expected["index"])
                for key in ("input", "paper", "calculated", "delta", "tolerance"):
                    self.assertEqual(float(actual[key]), expected[key], key)
                self.assertEqual(actual["passed"], str(expected["passed"]).lower())
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(saved, self.metrics)
            self.assertNotIn("comparisons", saved)
            self.assertNotIn("rows", saved)


class RejectionTests(unittest.TestCase):
    def test_bad_channel_inputs(self):
        for values in ((0.1, 0.2), (0.1, 0.2, 0.3, 0.4), None):
            with self.assertRaises(ValueError):
                rahn.bit_flip(values)
        for value in (float("nan"), float("inf"), -1.01, 1.01, "0.5", True):
            with self.assertRaises(ValueError):
                rahn.phase_flip((value, 0.2, 0.3))
            with self.assertRaises(ValueError):
                rahn.z_map(value)

    def test_bad_curve_selectors(self):
        for args in ((2, "bare", 0), (3, "x", 0), (7, "R", 0)):
            with self.assertRaises(ValueError):
                rahn.calculated_value(*args)
        for index in (-1, 1201, 1.0, True):
            with self.assertRaises(ValueError):
                rahn.calculated_value(3, "bare", index)
        with self.assertRaises(ValueError):
            rahn.calculated_value(6, "R", 1001)

    def test_malformed_or_shifted_reference_is_rejected(self):
        header = "figure,curve,index,x,y\n"
        cases = (
            "3,bare,0,901,590\n",  # translated x by two source units
            "3,bare,1,899,590\n",  # noncontiguous index
            "3,bare,0,899,589\n",  # outside plot
            "3,unknown,0,899,590\n",
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.csv"
            for row in cases:
                path.write_text(header + row, encoding="utf-8")
                with self.assertRaises(ValueError):
                    rahn.load_reference(path)
            path.write_text("figure,curve,index,x\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                rahn.load_reference(path)


if __name__ == "__main__":
    unittest.main()
