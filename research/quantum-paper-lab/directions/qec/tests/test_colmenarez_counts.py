"""Integer-grid and archived-data checks; standard library only."""
import csv
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import colmenarez_counts as counts


class CountsTests(unittest.TestCase):
    def test_exact_synthetic_wald(self):
        q = 20/10_000_000
        h = math.sqrt(q*(1-q)/10_000_000)
        r = counts.diagnose(q, h, 10_000_000, epsilon=1e-8)
        self.assertTrue(r["joint"])
        self.assertEqual((r["count_low"], r["count_high"]), (20, 20))
        self.assertFalse(counts.diagnose(q, h, 5_000_000, epsilon=1e-8)["joint"])

    def test_fractional_count_rejected(self):
        r = counts.diagnose(20.5/10_000_000, 4e-7, 10_000_000, epsilon=1e-8)
        self.assertFalse(r["integer_ok"])
        self.assertFalse(r["joint"])

    def test_wilson_midpoint_inversion(self):
        q, h, _ = counts.interval(20, 10_000_000, "wilson_midpoint", 1.)
        r = counts.diagnose(q, h, 10_000_000, "wilson_midpoint", 1., 1e-8)
        self.assertEqual(r["count"], 20)
        self.assertTrue(r["joint"])
        # A rate-centered Wilson bar is asymmetric at small counts.
        q, h, offset = counts.interval(20, 10_000_000, "wilson_rate", 1.)
        self.assertGreater(offset, .0003*q)
        self.assertFalse(counts.diagnose(q, h, 10_000_000, "wilson_rate")["joint"])

    def test_coordinate_amplification(self):
        q, h, _ = counts.interval(100_000, 10_000_000, "wald", 1.)
        # Endpoint rounding of 5e-5*q may exceed a percent of a short bar.
        self.assertTrue(counts.diagnose(q, h+4e-5*q, 10_000_000)["joint"])
        self.assertFalse(counts.diagnose(q, h+4e-5*q, 10_000_000, epsilon=1e-5)["joint"])

    def test_discrete_bar_intersection(self):
        for model in counts.MODELS:
            q = .1
            h = .02
            n = 100
            eps = .02
            r = counts.diagnose(q, h, n, model, 1., eps)
            brute = any(abs(c-q) <= eps*q and abs(w-h) <= eps*q
                        and abs(s) <= (.0003+eps)*q
                        for c,w,s in (counts.interval(k,n,model,1.) for k in range(n+1)))
            self.assertEqual(r["joint"], brute, model)

    def test_budget_confidence_degeneracy(self):
        q = 409/10_000_000
        h = math.sqrt(q*(1-q)/10_000_000)
        self.assertTrue(counts.diagnose(q,h,10_000_000,"wald",1.,1e-8)["joint"])
        self.assertTrue(counts.diagnose(q,h,40_000_000,"wald",2.,1e-8)["joint"])

    def test_invalid(self):
        for q,h in ((0.,1e-8), (.1,0.), (float("nan"),.01), (.1,float("inf"))):
            with self.assertRaises(ValueError):
                counts.diagnose(q,h,10_000_000)

    def test_archive_and_output(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            output = Path(tmp)/"metrics.json"
            counts.main(["--output",str(output)])
            metrics = json.loads(output.read_text())
            with output.with_name("comparison.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 362)
            self.assertEqual(len(metrics["groups"]), 30)
            self.assertEqual(metrics["combined_in_tolerance"], 360)
            self.assertEqual({(r["layout"],r["scheme"],r["d"],r["index"])
                              for r in metrics["original_outside"]},
                             {("rotated","UEA",7,4),("unrotated","ME",7,3)})
            self.assertFalse(metrics["author_budget_known"])
            self.assertFalse(metrics["paper_reproduced"])
            for row in metrics["original_outside"]:
                self.assertTrue(row["wald_10M_joint"])
            wald = next(c for c in metrics["summary"]["candidates"]
                        if c["shots"]==10_000_000 and c["z"]==1 and c["model"]=="wald")
            self.assertEqual(wald["sensitivity"]["0.0001"]["joint"],362)
            self.assertEqual(wald["sensitivity"]["5e-05"]["joint"],352)


if __name__ == "__main__":
    unittest.main()
