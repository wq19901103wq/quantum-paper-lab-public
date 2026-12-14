"""Check readings, the empty-cavity constraint and the archived comparisons."""
import csv
import json
import unittest

from scripts import neutral_figure as fig, neutral_gates as gates


class NeutralGateTests(unittest.TestCase):
    def test_plot_paths(self):
        self.assertEqual(list(fig.decode("2 -1 0 3 10 4 3")), [(10, 4), (10, 7), (12, 6)])
        with self.assertRaises(ValueError):
            list(fig.decode("0 1 2"))
        ref = fig.reference()
        self.assertEqual(sum(len(c) for (p, _), c in ref.items() if p == "A"), 4790)
        x, y, tol = next(fig.calibrate("B", ref["B", "100"]))
        self.assertEqual(x, 2)
        self.assertAlmostEqual(y, .99357265, places=8)
        self.assertAlmostEqual(tol, 1/18000)

    def test_piecewise_linear_overlap(self):
        # f(t) = t and r(t) = 1 - t on a scaled common interval.
        paths = {("A", "c12"): [(355, 1323), (365, 1313), (360, 1317), (360, 1319)],
                 ("A", "c8"): [(355, 1313), (365, 1323)]}
        estimate = gates.shape_estimate(paths)
        self.assertEqual(estimate["nodes"], 3)
        self.assertAlmostEqual(estimate["absolute_overlap"], .5)
        self.assertAlmostEqual(estimate["ideal_other_branches"]["2"], (.75+.25*.5)**2)

    def test_bound_from_empty_cavity(self):
        est = gates.shape_estimate(fig.reference())
        self.assertEqual(est["nodes"], 829)
        for T in (100, 210):
            overlap = gates.fixed.branch(0, 0, T, 0, .025)["overlap"]
            for n, paper, tol in fig.calibrate("B", fig.reference()["B", str(T)]):
                bound = ((abs(overlap)+2**n-1)/2**n)**2
                self.assertLess(bound, paper-tol)
                if T == 210:
                    self.assertLess(est["ideal_other_branches"][str(int(n))], paper)

    def test_archived_results(self):
        base = fig.REFERENCE.parent
        data = json.loads((base/"metrics.json").read_text())
        self.assertFalse(data["paper_reproduced"])
        self.assertEqual(data["estimate_from_A"], gates.shape_estimate(fig.reference()))
        with (base/"curves.csv").open() as f:
            rows = list(csv.DictReader(f))
        for model, losses, moving in (("printed", 0, 0), ("half", 48, 1)):
            self.assertEqual(data[model]["above_upper_bound"], 8)
            self.assertEqual(data[model]["ranges_below_1e_4"], 8)
            self.assertLess(max(data[model]["diagnostics"].values()), 1e-6)
            def count(panel, curves):
                return sum(abs(float(r["value"])-float(r["paper"])) <= float(r["tolerance"])
                           for r in rows if r["model"] == model and r["panel"] == panel
                           and r["curve"] in curves)
            self.assertEqual(count("A", gates.BRANCHES), 4790)
            self.assertEqual(count("C", ("2", "3", "4")), losses)
            self.assertEqual(count("C", ("empirical",)), 10)
            self.assertEqual(count("D", ("moving",)), moving)
