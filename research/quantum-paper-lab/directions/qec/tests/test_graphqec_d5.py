"""Check parity inversion, grid, source count budgets and threshold fit."""

import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_d5 as g


class ComparisonTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = g.analyze()

    def test_parity(self):
        for d in g.DS:
            r, se = g.estimate(120, 10000, d)
            self.assertAlmostEqual((1 - (1 - 2 * r) ** d) / 2, 0.012)
            self.assertGreater(se, 0)
        with self.assertRaises(ValueError):
            g.estimate(50, 100, 5)

    def test_cm(self):
        summary = self.result["summary"]
        self.assertEqual(summary["s1_within"], 69)
        self.assertLess(summary["max_marker_error_pt"], 0.02)
        self.assertEqual(summary["shots_added"], 26010000)
        failed = [
            r
            for r in self.result["rows"]
            if r["method"] == "ConcatMatching" and not r["within"]
        ]
        self.assertEqual([(r["d"], r["p"]) for r in failed], [(7, 0.0045)])
        self.assertEqual(
            (failed[0]["author_errors"], failed[0]["errors"]), (7101, 7538)
        )

    def test_table(self):
        rows = [r for r in self.result["rows"] if r["p"] == 0.005 and r["d"] == 5]
        self.assertEqual(len(rows), 3)
        for r in rows:
            self.assertAlmostEqual(r["delta"], r["local"] - r["initial"])
            self.assertAlmostEqual(r["vs_print"], r["local"] - r["print_value"])
            self.assertEqual(r["within"], abs(r["delta"]) < r["limit"])

    def test_grid_precision(self):
        import csv
        import math

        misses = []
        for d in (3, *g.DS):
            base = g.DATA if d == 3 else g.HERE
            with (base / "comparison.csv").open() as f:
                archived = {
                    float(r["p"]): r
                    for r in csv.DictReader(f)
                    if int(r.get("d", 3)) == d and r["method"] == "ConcatMatching"
                }
            data = g.read(g.HERE / f"grid-{d}.json")
            self.assertEqual([r["p"] for r in data], [0.0045, 0.0055])
            for r in data:
                p = r["p"]
                self.assertEqual((r["d"], r["shots"]), (d, 80000))
                self.assertEqual(math.nextafter(p, math.inf), r["linspace"])
                self.assertEqual(len(set(r["dem"])), 2)
                for key in ("syndromes", "labels", "predictions"):
                    self.assertEqual(r["changed_" + key], 0)
                self.assertEqual(r["rounded_errors"], int(archived[p]["errors"]))
                self.assertEqual(r["linspace_errors"], r["rounded_errors"])
                self.assertEqual(r["author_errors"], int(archived[p]["author_errors"]))
                self.assertAlmostEqual(r["delta"], float(archived[p]["delta"]))
                self.assertAlmostEqual(
                    r["limit"], float(archived[p]["limit" if d > 3 else "tolerance"])
                )
                if abs(r["delta"]) > r["limit"]:
                    misses.append((d, p))
        self.assertEqual(misses, [(7, 0.0045)])

    def test_logfit(self):
        rows = [
            dict(
                method="ConcatMatching",
                p=p,
                d=d,
                y=0.02 * (p / 0.005) ** (0.6 * ((3 * d * d + 1) // 4) ** 0.55),
            )
            for d in g.DS
            for p in g.GRID
        ]
        out = g.fit(rows, "y", 0.0075)
        self.assertAlmostEqual(out["p_th"], 0.005, places=9)
        self.assertAlmostEqual(out["beta"], 0.55, places=7)
        with self.assertRaises(ValueError):
            g.fit(rows[1:], "y", 0.0075)

    def test_counts(self):
        stats = self.result["published_counts"]
        self.assertEqual(len(stats), 4)
        self.assertEqual(
            {key for key, r in stats.items() if r["within"]},
            {"ColorCode/ConcatMatching", "ColorCode/GraphQEC"},
        )
        self.assertAlmostEqual(
            self.result["fits"]["legacy"]["initial"]["p_th"], 0.005299, delta=5e-7
        )
        self.assertFalse(self.result["fits"]["legacy"]["local"]["within"])


if __name__ == "__main__":
    unittest.main()
