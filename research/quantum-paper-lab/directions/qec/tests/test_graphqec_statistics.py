"""Offline tests of v3 statistics; no decoder or NumPy dependency."""
import csv
import importlib.util
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/graphqec_statistics.py"
spec = importlib.util.spec_from_file_location("statistics_v3", SCRIPT)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class StatisticsTests(unittest.TestCase):
    def test_event_not_parity(self):
        self.assertAlmostEqual(s.event(0.2), 1 - 0.8 ** (1 / 6), delta=1e-12)
        self.assertGreater(abs(s.event(0.2) - (1 - 0.6 ** (1 / 6)) / 2), 0.001)
        for p in (0, 0.001, 0.2, 1):
            self.assertAlmostEqual(1 - (1 - s.event(p)) ** 6, p, delta=1e-12)
        for p in (-0.1, 1.1):
            with self.assertRaises(ValueError):
                s.event(p)

    def test_wilson_score_equation(self):
        for n, b in ((100, 0), (100, 100), (80000, 6116), (149586.07332799007, 6147.520157301242)):
            p = b / n
            lo, hi = s.wilson(b, n)
            self.assertLessEqual(lo, p)
            self.assertGreaterEqual(hi, p)
            for endpoint in (lo, hi):
                self.assertAlmostEqual(n * (p - endpoint) ** 2,
                                       s.Z ** 2 * endpoint * (1 - endpoint), delta=1e-10)

    def test_square_bounds_exhaustive(self):
        for b in range(1, 4):
            groups = {}
            for values in itertools.product(range(1, 13), repeat=b):
                groups.setdefault(sum(values), []).append(sum(x*x for x in values))
            for l, squares in groups.items():
                self.assertEqual(s.square_bounds(b, l), [min(squares), max(squares)])
        self.assertEqual(s.square_bounds(0, 0), [0, 0])
        with self.assertRaises(ValueError):
            s.square_bounds(2, 25)

    def test_population_moments(self):
        hist = [3, 1, 2] + [0] * 10
        result = s.statistics(6, 3, 5, hist)
        values = [0, 0, 0, 1, 2, 2]
        mean = sum(values) / 6
        variance = sum((x - mean) ** 2 for x in values) / 6
        self.assertAlmostEqual(result["variance_x"], variance, delta=1e-12)
        self.assertAlmostEqual(result["D"], variance / mean, delta=1e-12)
        self.assertIsNone(s.statistics(6, 3, 5)["marginal_wilson95"])
        with self.assertRaises(ValueError):
            s.statistics(6, 2, 5, hist)

    def test_archive_and_table1(self):
        result = s.calculate()
        self.assertEqual(len(result["records"]), 14)
        self.assertEqual(sum(v["local"]["N"] for v in result["records"]), 11610000)
        for row in result["records"]:
            local, author = row["local"], row["author"]
            n, b, l = s.validate_hist(local["histogram"])
            self.assertEqual((n, b, l), (local["N"], local["B"], local["L"]))
            self.assertLessEqual(local["sum_x2_bounds"][0], local["sum_x2"])
            self.assertGreaterEqual(local["sum_x2_bounds"][1], local["sum_x2"])
            self.assertIsNone(author["marginal_wilson95"])
            self.assertAlmostEqual(row["difference"]["marginal_per_round_event"],
                                   s.event(l / (n*12)) - s.event(author["L"] / (n*12)), delta=1e-12)
        t = result["table1_p005"]
        self.assertEqual(t["author_recomputed"]["B"], 6116)
        self.assertEqual(t["local"]["sum_x2"], 262249)
        self.assertAlmostEqual(t["local"]["variance_x"], 3.0349032485937504, delta=1e-12)
        self.assertAlmostEqual(t["local"]["marginal_per_round_event"], 0.0069698017924362254, delta=1e-12)
        self.assertEqual(next(v for v in result["records"] if v["p"] == .005)["legacy"]["verdict"], "outside")
        self.assertIsNone(t["v3_printed"])

    def test_v2_simulations(self):
        cells = s.simulation_cells()
        self.assertEqual(len(cells), 19)
        self.assertEqual(sum(r["decoder"] == "GraphQEC" for r in cells), 7)
        for row in cells:
            self.assertTrue(row["mean_pass"] and row["std_pass"])
            q = int(row["errors"])/(int(row["shots"])*int(row["k"]))
            self.assertAlmostEqual(1-2*q, (1-2*row["parity"])**(1+int(row["rmax"])))

    def test_cli_json_csv(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
            output = Path(folder) / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(output)], check=True)
            data = json.loads(output.read_text())
            raw = output.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r", raw)
            rows = list(csv.DictReader(raw.decode().splitlines()))
            self.assertEqual(len(rows), 14)
            self.assertEqual(json.loads(rows[8]["local_histogram"]), data["records"][8]["local"]["histogram"])
            self.assertEqual(rows[8]["author_marginal_wilson95"], "")


if __name__ == "__main__":
    unittest.main()
