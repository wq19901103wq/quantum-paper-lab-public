import csv
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bk_mesh as bk


class Mesh(unittest.TestCase):
    def test_photon_number(self):
        prob = [(n, 2.25**n/(math.factorial(n)*math.sinh(2.25))) for n in range(1, 42, 2)]
        self.assertAlmostEqual(sum(v for _, v in prob), 1, places=14)
        for s in (.01, bk.S, .42):
            row = bk.photon_bound(s)
            b = 1+2*s
            # Integrate exp[-(2+1/s)t] L_n(4t) term by term in t = |alpha|^2.
            def contribution(n):
                polynomial = math.fsum(math.comb(n, k)*(-4*s/b)**k for k in range(n+1))
                return 2*(-1)**n*polynomial/(math.pi*b)
            center = math.fsum(v*contribution(n) for n, v in prob)
            self.assertAlmostEqual(center, row["center"], places=13)
            self.assertAlmostEqual(center, bk.proj.wigner(0, 0, s), places=13)
            self.assertLess(row["lower"], center)
        bound = bk.photon_bound(bk.S)
        self.assertGreater(bound["lower"], -.260)
        self.assertGreater(bound["required_p1"], bound["p1"])
        with self.assertRaises(ValueError):
            bk.photon_bound(1.)

    def test_projected_envelope(self):
        result = bk.projected_bound(892)
        self.assertGreater(result["gap_after_12"], 22)
        for n in (37, 60, 120):
            for row in bk.mesh(bk.S, 1, n, n):
                self.assertLess(max(y for _, y in row)+2.5, result["row_upper"])

    def test_stroke_geometry(self):
        # Each strip follows the same straight line y=2u, well past both edges.
        net = [[(u, 2*u) for u in (lo, hi)] for lo, hi in [(-500, 500), (-450, 450)]]
        for radius, half in bk.STYLES.values():
            edges = bk.wire(net, radius, half)
            for side, direction in (("top", -1), ("bottom", 1)):
                for u, y in edges[side]:
                    self.assertAlmostEqual(y, 2*u+direction*(2*half+radius*math.sqrt(5)), places=10)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"metrics.json"
            r = bk.run(path)
            self.assertTrue(r["original_grid_checks"])
            self.assertEqual(r["inferred_mesh"], [60, 60])
            self.assertFalse(r["paper_reproduced"])
            for value in r["fidelities"].values():
                self.assertLess(abs(value["delta"]), .00005)
            self.assertGreater(r["display_only_overlap"], .76)
            for case, failures in [("input", 1), ("quantum", 974), ("display_only", 0)]:
                col = r["panels"][case]["column"]
                self.assertEqual(sum(edge[way]["count_over_12"] for edge in col.values()
                                     for way in ("paper_to_sim", "sim_to_paper")), failures)
            self.assertEqual(r["panels"]["quantum"]["integral"], 1)
            self.assertGreater(r["panels"]["display_only"]["integral"], 1.2)
            with path.with_name("comparison.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 3*3*2*721)
            self.assertEqual(len({(r["case"], r["style"], r["edge"], r["u"]) for r in rows}), len(rows))
