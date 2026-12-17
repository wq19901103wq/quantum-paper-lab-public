"""Regression tests for strict rounded-corner geometry and full Fig. 8 scan."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/"scripts"/"cat_corners.py"
sys.path.insert(0, str(SCRIPT.parent))
from cat_corners import classify_length, corner_width_bound


class CornerGeometryTests(unittest.TestCase):
    def test_row_2363_axial_edges_are_shorter_than_four(self):
        first = corner_width_bound(((861,1455),(862,1454)))
        second = corner_width_bound(((867,1455),(866,1456)))
        self.assertAlmostEqual(first, 2*math.sqrt(2))
        self.assertAlmostEqual(second, 2*math.sqrt(2))
        self.assertLess(first, 4.0)
        self.assertAlmostEqual(4-first, 4-2*math.sqrt(2))

    def test_midpoint_rounding_length_interval(self):
        low, high, status = classify_length(math.sqrt(2))
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 2*math.sqrt(2))
        self.assertEqual(status, "impossible_ge4")
        self.assertEqual(classify_length(4+math.sqrt(2))[2], "guaranteed_ge4")
        self.assertEqual(classify_length(4.0)[2], "possible_ge4")

    def test_full_scan_cli_and_grouped_archive(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            out = Path(tmp)/"metrics.json"
            subprocess.run([sys.executable,"-B",str(SCRIPT),"--output",str(out)],check=True)
            metrics = json.loads(out.read_text())
            with out.with_name("comparison.csv").open(newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(metrics["full_population_points"],1259)
            self.assertEqual((metrics["solid_points"],metrics["dashed_points"]),(423,836))
            self.assertEqual(metrics["primary_reference"]["continuous_outside"],245)
            self.assertEqual(metrics["primary_reference"]["bezier_outside"],11)
            self.assertFalse(metrics["corner_2363"]["orthogonal_rectangle_feasible"])
            self.assertEqual(metrics["corner_2363"]["maximum_true_axial_lengths"],
                             [2*math.sqrt(2),2*math.sqrt(2)])
            self.assertEqual(sum(r["row_type"]=="group" for r in rows),9)
            self.assertTrue(any(r["row_type"]=="counterexample" and r["line"]=="2363"
                                for r in rows))
            self.assertEqual(metrics["joint_possible_total"]+
                             metrics["joint_impossible_total"],416)
            self.assertEqual(metrics["joint_impossible_total"],24)
            self.assertEqual(metrics["joint_guaranteed_total"],331)
            self.assertNotIn(tmp,out.read_text())
            self.assertNotIn(b"\r",out.with_name("comparison.csv").read_bytes())


if __name__=="__main__":
    unittest.main()
