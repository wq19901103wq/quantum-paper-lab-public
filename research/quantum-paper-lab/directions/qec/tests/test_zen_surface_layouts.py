import copy
import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_surface_layouts as m


class Layouts(unittest.TestCase):
    def test_wire_order(self):
        ref = m.load("zen-fig21-surface.json")
        self.assertEqual(len(m.all_to_all(ref)["cx"]), 11)
        alt = copy.deepcopy(ref)
        gates = alt["appendix_m"]["cx"]
        gates[0], gates[4] = gates[4], gates[0]
        with self.assertRaises(ValueError):
            m.all_to_all(alt)

    def test_ideal_and_single_errors(self):
        spec = m.all_to_all(m.load("zen-fig21-surface.json"))
        ops, _ = m.z.circuits(spec, 0)
        words = m.load("zen-table1.json")["code_generators"]["Surface-17"]
        zs = [w for w in words if "Z" in w]
        rec, decision = m.z.decision_table(m.z.data_masks(zs))
        self.assertEqual([decision[1 << k] for k in range(9)], [0] * 9)
        m.z.check_ideal(ops, "flag", words)
        checks = [m.z.observable(w) for w in zs + ["Z" * 9]]
        checks.append(m.z.observable("I" * 9, 9))
        a, q = m.z.exact(ops, checks, np.array([0.0, 1e-7, 1e-6]), rec)
        self.assertEqual((a[0], q[0]), (1.0, 0.0))
        self.assertAlmostEqual(q[2] / q[1], 100, delta=0.001)

    def test_archived_counts_and_separate_panels(self):
        summary = json.loads(
            (m.ROOT / "results/zen-surface-layouts-20261216/metrics.json").read_text()
        )
        with (
            m.ROOT / "results/zen-surface-layouts-20261216/comparison.csv"
        ).open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 160)
        self.assertEqual(
            sum(
                int(r["shots"])
                for r in rows
                if r["panel"] == "21a" and r["circuit"] in ("grid", "all")
            ),
            400_000_000,
        )
        for tag, expected in [
            ("all", (20, 20)),
            ("grid", (13, 11)),
            ("9_0.stim", (13, 15)),
            ("9_5.stim", (13, 15)),
        ]:
            self.assertTrue(summary[tag]["order_passed"])
            for panel, count in zip(("21a", "21b"), expected):
                points = [
                    r for r in rows if r["panel"] == panel and r["circuit"] == tag
                ]
                self.assertEqual(sum(r["passed"] == "True" for r in points), count)
                self.assertLess(max(abs(float(r["z"])) for r in points), 5)
                for r in points:
                    if r["paper"]:
                        self.assertAlmostEqual(
                            float(r["exact"]) - float(r["paper"]), float(r["delta"])
                        )
                    else:
                        self.assertEqual((r["passed"], r["delta"]), ("", ""))

    def test_ordering(self):
        # A constant reference and linear difference 7p - 2.
        full = {"num": [2], "den": [7]}
        grid = {"num": [0, 1], "den": [1, 1]}
        result = m.compare_layouts(grid, full, "num", "den")
        self.assertEqual(result["sign_changes"], 1)
        lo, hi = result["crossing_p"]
        self.assertLess(lo, 2 / 7)
        self.assertGreater(hi, 2 / 7)
        with self.assertRaises(ValueError):
            m.compare_layouts(full, full, "num", "den")

    def test_surface_crossing(self):
        summary = json.loads(
            (m.ROOT / "results/zen-surface-layouts-20261216/metrics.json").read_text()
        )
        for tag in ("grid", "9_0.stim", "9_5.stim"):
            for metric in ("acceptance_vs_full", "error_vs_full"):
                item = summary[tag][metric]
                self.assertTrue(item["grid_lower_at_small_p"])
                if tag == "grid" and metric == "error_vs_full":
                    lo, hi = item["crossing_p"]
                    self.assertLess(0.28493941, lo)
                    self.assertLess(hi, 0.28493942)
                else:
                    self.assertIsNone(item["crossing_p"])

    def test_center_sensitivity(self):
        row = dict(paper=0.4, lower=0.399, upper=0.401)
        self.assertEqual(m.sensitivity([row], "21a"), [0, 1])
        self.assertEqual(m.sensitivity([row], "21b"), [0, 1])


if __name__ == "__main__":
    unittest.main()
