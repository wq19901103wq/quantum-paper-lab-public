"""Tests for common seed-weight feasibility (stdlib only)."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mot_mixture as mm


class MixtureTests(unittest.TestCase):
    def test_range_and_pair_bounds(self):
        bnd, lo, hi = mm.range_bound([0.0, 1.0], 0.9)
        self.assertEqual((bnd, lo, hi), (0.0, 0.0, 1.0))
        bnd, cert = mm.pair_bound([0.0, 1.0], [1.0, 0.0], 0.9, 0.9)
        self.assertAlmostEqual(bnd, 0.4, places=12)
        self.assertAlmostEqual(cert["lower_bound_Gamma"], bnd, places=15)
        for x, y in ((0.0, 1.0), (1.0, 0.0)):
            self.assertGreaterEqual(max(abs(x - 0.9), abs(y - 0.9)) + 1e-12, bnd)

    def test_status_branches(self):
        labels = ["a:1", "b:1"]
        r = mm.analyze_constraints(labels, [[0.0, 1.0], [1.0, 0.0]], [0.9, 0.9], tol=0.3)
        self.assertEqual(r["status"], "infeasible_certified")
        self.assertEqual(r["certificate_kind"], "two_coordinate_convex_hull")
        self.assertTrue(r["two_coordinate_convex_hull"]["strictly_stronger_than_single"])
        r = mm.analyze_constraints(labels, [[0.0, 1.0], [1.0, 0.0]], [0.5, 0.6], tol=0.08)
        self.assertEqual(r["status"], "undecided")
        self.assertNotIn("infeasible", r["status"])
        r = mm.analyze_constraints(labels, [[2.099, 2.101], [2.1, 2.1]], [2.2, 2.1], tol=0.05)
        self.assertEqual(r["status"], "infeasible_certified")
        self.assertEqual(r["certificate_kind"], "single_coordinate")
        r = mm.analyze_constraints(["x:1"], [[0.0, 1.0]], [0.5], tol=0.6)
        self.assertEqual(r["status"], "feasible_witness")
        self.assertEqual(r["witness"]["kind"], "uniform")

    def test_prejump_shared_mean_contradiction(self):
        red = [[[1.0] * 15 + [0.0] * 10 for _ in range(4)] for _ in range(2)]
        paper = {"no_shift": [1.0] * 25, "with_shift": [1.0] * 25}
        p = mm.pre_jump_check(red, paper, 4)
        self.assertIsNone(p["first_contradiction_step"])
        paper["with_shift"][0] = 1.05
        p = mm.pre_jump_check(red, paper, 4)
        self.assertEqual(p["first_contradiction_step"], 1)
        self.assertTrue(p["all_command_columns_identical_across_conditions"])

    def test_cli_metrics_csv_lf_determinism(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "metrics.json"
            self.assertEqual(mm.main(["--output", str(out)]), 0)
            first = (out.read_bytes(), out.with_name("comparison.csv").read_bytes())
            mm.main(["--output", str(out)])
            second = (out.read_bytes(), out.with_name("comparison.csv").read_bytes())
            self.assertEqual(first, second)
            self.assertNotIn(b"\r", first[0])
            self.assertNotIn(b"\r", first[1])
            self.assertNotIn(str(Path(tmp)).encode(), first[0])
            m = json.loads(first[0])
            self.assertEqual(len(m["per_step"]), 50)
            f = m["feasibility"]
            self.assertEqual(f["full_1_to_25"]["status"], "infeasible_certified")
            self.assertEqual(f["late_16_to_25"]["status"], "infeasible_certified")
            self.assertTrue(f["early_1_to_15"]["two_coordinate_convex_hull"]
                            ["strictly_stronger_than_single"])
            self.assertEqual(m["pre_jump_steps_1_to_15"]["first_contradiction_step"], 1)
            self.assertEqual(m["equal_weight"]["count_within_0p01_of_50"], 3)
            with out.with_name("comparison.csv").open(encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 50)


if __name__ == "__main__":
    unittest.main()
