"""Common-cutoff endpoint, signed-data and frozen-data regression tests."""

import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/sivak_cutoff.py"
spec = importlib.util.spec_from_file_location("cutoff", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class CutoffTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.rows = m.analyze()

    def test_ties_strict_cutoff_and_terminal(self):
        rows = [{"x": x} for x in (-1.0, 0.0, 0.0, 2.0)]
        self.assertEqual(list(m.states(rows)), [(-1.0, 0.0), (0.0, 2.0), (2.0, None)])
        for lo, hi in m.states(rows):
            c = hi if hi is not None else math.nextafter(lo, math.inf)
            self.assertEqual(
                [r for r in rows if r["x"] < c], [r for r in rows if r["x"] <= lo]
            )

    def test_negative_data_not_clipped(self):
        rows = [dict(x=-2, y=-4), dict(x=1, y=-1)]
        self.assertEqual(m.fit(rows), 7 / 5)
        self.assertIsNone(m.fit([dict(x=0, y=100)]))
        self.assertEqual(
            m.merge_intervals([(0, 1, {}), (1, 2, {}), (3, None, {})]),
            [[0, 2], [3, None]],
        )

    def test_common_acceptance_and_coverage(self):
        a = self.result["scenarios"]
        self.assertEqual(self.result["original_grid_states"], 766)
        for i in range(0, 12, 3):
            self.assertEqual([x["compatible_states"] for x in a[i : i + 3]], [76, 3, 0])
            self.assertAlmostEqual(
                a[i]["minimax_absolute_relative"], 0.008700668427414127
            )
        first = a[0]["beams"]
        self.assertGreater(first[0]["d15_over_d13_minus1"][0], 0)
        self.assertLess(first[1]["d15_over_d13_minus1"][0], 0)
        self.assertGreater(first[1]["d15_over_d13_minus1"][1], 0)
        self.assertLess(first[2]["d15_over_d13_minus1"][1], 0)
        self.assertEqual([b["min_points_per_distance"][0] for b in first], [21, 27, 35])
        self.assertEqual(len(self.rows), 36)

    def test_pairing_and_local_direction(self):
        a = self.result
        self.assertEqual((a["pairing"]["all"], a["pairing"]["visible"]), (323, 315))
        err = a["pairing"]["errors"]
        self.assertLess(err["reciprocal"]["x"][1], 0.000026)
        self.assertLess(err["reciprocal"]["y"][1], 0.000076)
        self.assertGreater(err["caption"]["mae"][0], 0.2)
        for r in a["local_fixed_window"].values():
            self.assertLess(r["paper_change"], 0)
            self.assertGreater(r["local_change"], 0)

    def test_cli_fresh_directory_and_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "new" / "metrics.json"
            command = [sys.executable, "-B", str(SCRIPT), "--output", str(out)]
            subprocess.run(command, check=True)
            self.assertEqual(json.loads(out.read_text()), self.result)
            with out.with_name("comparison.csv").open(newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 36)
            before = out.read_bytes()
            subprocess.run(command, check=True)
            self.assertEqual(before, out.read_bytes())


if __name__ == "__main__":
    unittest.main()
