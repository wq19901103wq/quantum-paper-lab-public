"""Independent physical and feasible-state checks."""

import importlib.util
import math
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("w_paths", SCRIPTS / "w_paths.py")
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)


class PathsTests(unittest.TestCase):
    def test_all_positions_are_not_passive(self):
        for fig in (11, 12):
            for o in range(4):
                for i in range(4):
                    d = p.physical(fig, o, i)
                    self.assertLess(d["defect_principal_minor"], -1e-5)
                    self.assertGreater(abs(d["column_overlap"]), 0.01)
                    raw = p.network(fig, o, i, "click")
                    # Frobenius scaling bounds the operator norm by one.
                    scale = d["contraction_scale"]
                    self.assertAlmostEqual(
                        sum((scale * v) ** 2 for row in raw for v in row), 1.0
                    )

    def test_single_element_and_eq30(self):
        for fig in (11, 12):
            ideal = p.w.network(fig, "output", 0, "eq30")
            for o in range(4):
                for i in range(4):
                    raw = p.network(fig, o, i, "click")
                    for j in range(4):
                        for k in range(4):
                            self.assertAlmostEqual(
                                raw[j][k],
                                ideal[j][k]
                                * (math.sqrt(0.6) if (j, k) == (o, i) else 1),
                            )
                    normed = p.network(fig, o, i, "eq30")
                    for row in normed:
                        self.assertAlmostEqual(sum(v * v for v in row), 1.0)
                    a = [0.5, 0.5, 0.5, 0.5]
                    f = p.w.observe(a, normed, "eq30")[1]
                    self.assertAlmostEqual(
                        p.w.observe(a, normed, "eq30")[0], sum(x * (1 - x) for x in f)
                    )
                    scaled = [[v * 0.2 for v in row] for row in raw]
                    self.assertAlmostEqual(
                        p.w.observe(a, raw, "click")[0],
                        p.w.observe(a, scaled, "click")[0],
                    )
                    renormed = [
                        [v / math.sqrt(sum(t * t for t in row)) for v in row]
                        for row in scaled
                    ]
                    for x, y in zip(normed, renormed):
                        for v, t in zip(x, y):
                            self.assertAlmostEqual(v, t)

    def test_feasible_blocks(self):
        for cut in ("1+3", "2+2"):
            for mode in ("eq30", "click"):
                row = dict(figure="12", cut=cut, R=".4", paper=".2")
                r = p.solve(row, 0, 0, mode, {})
                self.assertLess(r["constraint_error"], 1e-12)
                psi = [complex(*v) for v in r["state"]]
                self.assertAlmostEqual(sum(abs(v) ** 2 for v in psi), 1.0)
                self.assertAlmostEqual(
                    sum(abs(psi[1 << j]) ** 2 for j in range(4)), 0.1
                )

    def test_explicit_conflict_all_fixed_positions(self):
        row = dict(figure="11", cut="1+3", R=".1", paper=".17027056")
        for o in range(4):
            for i in range(4):
                r = p.solve(row, o, i, "eq30", {})
                self.assertAlmostEqual(r["delta"], 0.14435856432851127, places=12)
                self.assertLess(r["difference"], -0.02)
                self.assertLess(r["constraint_error"], 1e-12)

    def test_original_coordinates(self):
        _, rows = p.source_rows()
        self.assertEqual(len(rows), 37)
        self.assertEqual(len({(r["figure"], r["cut"], r["R"]) for r in rows}), 37)


if __name__ == "__main__":
    unittest.main()
