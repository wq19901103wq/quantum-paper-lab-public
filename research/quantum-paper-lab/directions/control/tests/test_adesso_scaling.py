import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adesso_scaling as a


class AdessoScaling(unittest.TestCase):
    def test_geometry_without_theory(self):
        p = np.array([[1450, 160, -22, 1200], [-110, 65, 670, 6600], [.04, .02, -.01, 1]])
        grid = [[a.project(p, x, y, i/10) for x, y in [(0, 0), (0, 1), (1, 1)]] for i in range(11)]
        ticks = [a.project(p, i/9, 0, 0) for i in range(10)]
        q, train, held = a.calibrate(grid, ticks)
        self.assertLess(max(train, held), 1e-6)
        base = a.project(p, .35, .79, 0)
        top = a.project(p, .35, .79, .426)
        np.testing.assert_allclose(a.read_edge(q, base, top), [.35, .79, .426], atol=1e-8)
        ticks[5] += [12, 0]
        self.assertGreater(a.calibrate(grid, ticks)[2], 10)

    def test_original_grid_and_labels(self):
        data = json.loads((a.BASE/"geometry.json").read_text())
        self.assertEqual([sum(k == j for k, *_ in data["curves"]) for j in sorted(a.COLORS.values())],
                         [47, 47, 45, 44, 41, 32])
        rows, g, t = a.read_bars(data)
        self.assertLess(max(g, t), 2.885)
        self.assertEqual([r["modes"] for r in rows], [*a.MODES[:-1], *a.MODES[1:]])
        self.assertLess(max(r["spread"] for r in rows), .005)
        data["bars"][1]["modes"] = 4
        with self.assertRaises(ValueError):
            a.read_bars(data)

    def test_trace_out_one_mode_before_taking_pt(self):
        cm = a.ghz_covariance(1.5, 10)
        self.assertAlmostEqual(a.fig2_theory(10, 1), a.direct_log_negativity(cm[:-2, :-2]), places=11)
        self.assertGreater(abs(a.fig2_theory(10, 1)-a.direct_log_negativity(a.ghz_covariance(1.5, 9))), .35)
        self.assertAlmostEqual(a.fig2_theory(3, 1), a.fig2_theory(3, 0))
        with self.assertRaises(ValueError):
            a.fig2_theory(2, 1)

    def test_mode_limit_is_distinct(self):
        self.assertGreater(a.fig2_theory("inf", 1)-a.fig2_theory(1000, 1), .0003)
        for series in (0, 1):
            self.assertAlmostEqual(a.fig2_theory(10**10, series), a.fig2_theory("inf", series), places=8)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = a.run(Path(tmp) / "metrics.json")
        for table, count in [("fig1", 256), ("fig2", 16), ("squeezing", 190)]:
            self.assertEqual(res[table]["passed"], count)
            self.assertEqual(res[table]["points"], count)
        self.assertEqual(res["hierarchy_points"], 1458)
        for k in ["max_pure_error", "vacuum_max", "full_error", "full_size_error"]:
            self.assertLess(res[k], 1e-9)
        for k in ["min_step", "min_positive"]:
            self.assertGreater(res[k], 0)
        self.assertTrue(res["dark_decreases"] and res["light_increases"] and res["same_at_three"])
        self.assertLess(res["max_limit"], res["bound"])
        self.assertEqual(res["mixed_points"], 16)
        self.assertGreater(res["min_physical"], 1)
        self.assertLess(max(res["mixed_errors"].values()), 1e-9)
        self.assertEqual(res["purity_covered"], 16)
        self.assertGreater(res["widest_interval"], .07)


if __name__ == "__main__":
    unittest.main()
