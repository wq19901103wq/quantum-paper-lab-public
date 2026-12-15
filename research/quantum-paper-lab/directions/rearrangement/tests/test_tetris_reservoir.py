"""Independent small-population enumeration and deterministic replay."""

import csv
import importlib.util
import io
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "reservoir", ROOT / "scripts/tetris_reservoir.py"
)
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)


class ReservoirTests(unittest.TestCase):
    def test_enumeration(self):
        for h in (2, 4, 6, 8):
            for m in range(1, h + 1):
                samples = list(itertools.combinations(range(h), m))
                counts = [sum(i < h // 2 for i in s) for s in samples]
                for n in range(m + 2):
                    exact = sum(x < n for x in counts) / len(samples)
                    self.assertAlmostEqual(R.shortage(m, n, h), exact, places=14)
        for m in range(1, 15):
            for n in range(m + 2):
                exact = sum(math.comb(m, k) for k in range(min(n, m + 1))) / 2**m
                self.assertAlmostEqual(R.shortage(m, n), exact, places=14)
        for h in (3, 2):
            with self.assertRaises(ValueError):
                R.shortage(4, 2, h)

    def test_geometry_and_independent_integer_formula(self):
        rows, _ = R.read_points()
        self.assertEqual(sum(p["observed"] for p in rows), 3821)
        r = Fraction(50965, 23716)
        for p in rows:
            m, n = p["sites"], p["N"]
            h = R.even_population(m, r)
            a = h // 2
            exact = sum(
                math.comb(a, k) * math.comb(a, m - k)
                for k in range(max(0, m - a), min(n - 1, a, m) + 1)
            ) / math.comb(h, m)
            self.assertAlmostEqual(R.shortage(m, n, h), exact, places=13)
            self.assertEqual(h % 2, 0)
            self.assertGreaterEqual(h, m)
        self.assertAlmostEqual(
            R.weighted(rows, [R.shortage(p["sites"], p["N"]) for p in rows]),
            0.013667043276645767,
            places=13,
        )

    def test_search_boundaries_and_extra_cells(self):
        data, _ = R.build()
        rows, _ = R.read_points()
        bounds = data["common_ratio"]["boundaries"]
        self.assertLess(bounds[0]["at_rate"], R.LOW)
        self.assertGreaterEqual(bounds[0]["right_rate"], R.LOW)
        self.assertLess(bounds[1]["at_rate"], R.HIGH)
        self.assertGreaterEqual(bounds[1]["right_rate"], R.HIGH)
        # Inspect every H breakpoint inside the returned feasible interval.
        lo = Fraction(data["common_ratio"]["lower_exclusive"])
        hi = Fraction(data["common_ratio"]["upper_inclusive"])
        edges = {hi}
        for p in rows:
            m = p["sites"]
            for h in range(R.even_population(m, lo), R.even_population(m, hi) + 1, 2):
                x = Fraction(h, m)
                if lo < x <= hi:
                    edges.add(x)
        for x in sorted(edges):
            rate = R.weighted(rows, R.reservoir_probs(rows, x))
            self.assertTrue(R.LOW <= rate < R.HIGH)
        self.assertEqual(
            [x["extra_sites"] for x in data["extra_sites_search"]["hits"]], [22]
        )
        cases = {x["name"]: x for x in data["scenarios"]}
        self.assertEqual(cases["fixed_half_minimum_H"]["rate"], 0)
        self.assertTrue(cases["fixed_half_minimum_H"]["old_observations_impossible"])
        self.assertLess(
            cases["fixed_half_window_midpoint"]["old_upper_tail_log10_bound"], -800
        )
        self.assertAlmostEqual(
            cases["iid_original"]["variance"], 3747.2863996463334, places=7
        )

    def test_fresh_directory_replay(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            output = Path(tmp) / "new/nested/metrics.json"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(ROOT / "scripts/tetris_reservoir.py"),
                    "--output",
                    str(output),
                ],
                cwd=tmp,
                check=True,
            )
            metrics, table = R.render()
            self.assertEqual(output.read_text(), metrics)
            self.assertEqual(output.with_name("comparison.csv").read_text(), table)
            archive = ROOT / "results/tetris-reservoir-20261216"
            if (archive / "metrics.json").exists():
                self.assertEqual((archive / "metrics.json").read_text(), metrics)
                self.assertEqual((archive / "comparison.csv").read_text(), table)
            self.assertEqual(len(list(csv.DictReader(io.StringIO(table)))), 112)


if __name__ == "__main__":
    unittest.main()
