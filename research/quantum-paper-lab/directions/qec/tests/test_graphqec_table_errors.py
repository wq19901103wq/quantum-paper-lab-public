"""Offline tests for Table 1 uncertainty reconstruction; no sampling."""

import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/graphqec_table_errors.py"
spec = importlib.util.spec_from_file_location("table_errors", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class TableErrorsTests(unittest.TestCase):
    def test_s11_and_delta(self):
        q, r = 0.03857708333333333, 6
        value = m.transform(q, r)
        h = 1e-8
        self.assertAlmostEqual(
            m.derivative(q, r),
            (m.transform(q + h, r) - m.transform(q - h, r)) / (2 * h),
            delta=1e-9,
        )
        self.assertAlmostEqual(value, 0.006646518870959544, delta=1e-15)
        with self.assertRaises(ValueError):
            m.transform(0.5, r)

    def test_whole_shot_variance_bounds(self):
        self.assertEqual(m.x2_bounds(2, 5, 3), (13, 13))
        self.assertEqual(m.x2_bounds(2, 4, 3), (8, 10))
        with self.assertRaises(ValueError):
            m.x2_bounds(1, 4, 3)

    def test_nineteen_rows_and_four_archives(self):
        result = m.calculate()
        self.assertEqual(len(result["records"]), 19)
        twelve = [r for r in result["records"] if r["source"]["k"] == "12"]
        self.assertEqual(len(twelve), 4)
        self.assertTrue(
            all(r["histogram"] and sum(r["histogram"]) == r["shots"] for r in twelve)
        )
        for row in result["records"]:
            self.assertAlmostEqual(
                sum(row["histogram"] or [0]), row["shots"] if row["histogram"] else 0
            )
            self.assertLessEqual(
                row["s11_se_whole_shot_population_bounds"][0],
                row["s11_se_whole_shot_population_bounds"][1],
            )
            self.assertAlmostEqual(
                row["s11_se_independent_bits"],
                row["q_se_independent_bits"] * m.derivative(row["q"], row["r"]),
                delta=1e-15,
            )

    def test_archived_errors_and_printed_intervals(self):
        records = m.calculate()["records"]
        self.assertTrue(
            all(
                r["published_se_rounds_to_print"]
                and abs(r["csv_se_minus_independent_bit_s11"]) < 1e-14
                for r in records
            )
        )
        self.assertEqual(
            [r["local_wrong_bits"] for r in records if r["k"] == 12],
            [8631, 39453, 5465, 21007],
        )
        self.assertEqual(
            [
                r["line"]
                for r in records
                if not r["rounded_se_band_overlaps_shot_bounds"]
            ],
            [227, 10, 241, 31],
        )
        self.assertAlmostEqual(
            records[2]["s11_se_whole_shot_hist_n_minus_1"], 0.0000030132, delta=5e-11
        )

    def test_exact_extremes(self):
        from itertools import product

        for k in range(1, 5):
            for b in range(1, 5):
                groups = {}
                for cells in product(range(1, k + 1), repeat=b):
                    groups.setdefault(sum(cells), []).append(sum(x * x for x in cells))
                for total, values in groups.items():
                    self.assertEqual(
                        m.x2_bounds(b, total, k), (min(values), max(values))
                    )

    def test_cli_writes_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)], check=True
            )
            data = json.loads(output.read_text())
            self.assertEqual(len(data["records"]), 19)
            raw = output.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", raw)
            self.assertEqual(len(list(csv.DictReader(raw.decode().splitlines()))), 19)


if __name__ == "__main__":
    unittest.main()
