"""Check complete vertex coverage and the tolerances of Supplementary Fig. 1."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import birnbaum_grid as grid
import birnbaum_peak_nodes as nodes


class GridTests(unittest.TestCase):
    def test_nested_grids(self):
        xs = [0.013 + i * .005 for i in range(30)]
        ranked = grid.infer_grid(xs)
        for r in ranked:
            self.assertLess(r["max_abs_x_residual"], 1e-12)

    def test_affine_bounds(self):
        points = [dict(index=i, computed=i, paper=1.2*i-.3) for i in range(3)]
        fit = grid.affine(points)
        self.assertTrue(fit["min_scale"] < 1.2 < fit["max_scale"])
        points[1]["paper"] += .01
        self.assertFalse(grid.affine(points)["feasible"])
        points[1]["computed"] = 0
        self.assertIn("equal_prediction_conflict", grid.affine(points))

    def test_scan_rejects_partial_coverage(self):
        points = [dict(x=0, paper=1)]*10 + [dict(x=1, paper=1)]
        self.assertEqual(grid.offsets(points, {0: dict(n4_transmission=1)})["full_coverage"], 0)

    def test_peak_states_and_full_figure(self):
        path = grid.BASE / "results/birnbaum-grid-20261217/peaks.csv"
        self.assertEqual(nodes.targets(), sorted(grid.load_states(path)))
        m, rows = grid.calculate(path)
        self.assertEqual((m["peak_nodes"],len(rows)), (75, 730+2*92))
        for step, passed in [("0",45),("0.005",21),("0.001",46)]:
            curves = m["grids"][step]["curves"]
            self.assertEqual(curves["T"]["passed"], passed)
            self.assertEqual(curves["log10_g2"]["passed"],20)
        self.assertEqual(m["full"]["curves"]["T"]["passed"],317)
        self.assertTrue(all(not r["affine"]["feasible"] for r in m["regions"].values()))


if __name__ == "__main__":
    unittest.main()
