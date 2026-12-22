import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/sivak_speed_order.py"
spec = importlib.util.spec_from_file_location("sivak_speed_order", SCRIPT)
speed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(speed)


class TestSpeedOrder(unittest.TestCase):
    def test_origin_fit_and_leave_one_out_remerge(self):
        rows = [{"x": str(x), "y": str(2*x)} for x in (1, 2, 4)]
        self.assertEqual(speed.fit(rows), 2)
        points = []
        for p, slope in ((1, 6), (10, 3), (30, 1)):
            for d in speed.DISTANCES:
                for x in (1, 2, 3):
                    for axis in ("reciprocal", "eq8"):
                        points.append({"P": str(p), "d": str(d), "model": "pilot",
                                       "axis": axis, "eligible": "true",
                                       "x": str(x), "y": str(slope*x)})
        paper = [{"P": str(p), "d": str(d), "visible": "true", "red_slope": "4",
                  "x": "0.5", "y": "2"} for p in speed.PARAMETERS for d in speed.DISTANCES]
        result = speed.calculate(points, paper, "reciprocal")
        self.assertTrue(result["ordering"]["strictly_slower_with_more_parameters"])
        self.assertEqual([r["slope"] for r in result["merged"]], [6, 3, 1])
        self.assertEqual(len(result["leave_one_distance_out"]), 9)
        self.assertAlmostEqual(result["leave_one_distance_out"][0]["slope"], 6)

    def test_archived_analysis_has_both_axes(self):
        result = speed.analyze()
        self.assertEqual([x["axis"] for x in result["axes"]], ["reciprocal", "eq8"])
        self.assertEqual(len(result["axes"][0]["leave_one_distance_out"]), 9)
        support = speed.read_csv(speed.DEFAULT_POINTS.with_name("support.csv"))
        for axis in result["axes"]:
            for row in axis["merged"]:
                ref, = [r for r in support if r["model"] == "pilot" and r["d"] == "pooled"
                        and r["axis"] == axis["axis"] and int(r["P"]) == row["P"]]
                self.assertAlmostEqual(row["slope"], float(ref["local"]), places=11)
                self.assertAlmostEqual(row["paper_scatter_slope"], float(ref["paper"]), places=11)
                self.assertEqual(row["n"], int(ref["n"]))
                self.assertEqual(row["red_line_slope"] is None, axis["axis"] == "eq8")
            self.assertTrue(all(axis["ordering"]["slope"]["after_deletion"]))

    def test_equation_uses_differences_before_clipping(self):
        rows = speed.read_csv(speed.DEFAULT_PAPER)
        before = speed.read_csv(speed.DEFAULT_PAPER.with_name("fig5b.csv"))
        with self.assertRaises(ValueError):
            speed.paper_points(rows[::-1], "eq8", before)
        with self.assertRaises(ValueError):
            speed.paper_points(rows, "other", before)
        with self.assertRaises(ValueError):
            speed.fit([])

    def test_fixed_is_not_pooled_with_pilot(self):
        for group in speed.analyze()["fixed"].values():
            self.assertEqual(len(group), 6)
            self.assertTrue(all(r["p1"] < r["p10"] for r in group))

    def test_refit_is_not_an_average_of_slopes(self):
        self.assertAlmostEqual(speed.fit([{"x":1,"y":3}, {"x":2,"y":2}]), 7/5)


if __name__ == "__main__":
    unittest.main()
