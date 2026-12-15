"""独立几何、解析模型与归档复算测试。"""
import importlib.util
import math
from pathlib import Path
import tempfile
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts/bk_projection.py"
SPEC = importlib.util.spec_from_file_location("bk_projection", PATH)
bk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bk)


class ProjectionTests(unittest.TestCase):
    def test_odd_parity_center(self):
        self.assertAlmostEqual(bk.wigner(0, 0, 0), -2/math.pi, places=14)
        self.assertAlmostEqual(bk.wigner(.3, -.7, bk.S), bk.wigner(-.3, .7, bk.S), places=14)
        b = 1+2*bk.S
        center = 2*(math.exp(-4.5/b)-math.exp(-9*bk.S/b))/(math.pi*b*(1-math.exp(-4.5)))
        self.assertAlmostEqual(bk.wigner(0, 0, bk.S), center, places=14)

    def test_distance_geometry(self):
        a = [(0, 0), (1, 1), (2, 0)]
        b = [(0, 2), (1, 2), (2, 2)]
        self.assertEqual(bk.distances(a, b), [2, 1, 2])
        self.assertAlmostEqual(bk.distances([(1, 0)], [(0, 0), (2, 2)], True)[0],
                               1/math.sqrt(2))
        self.assertEqual(bk.distances([(-2, 0)], [(0, 0), (2, 2)], True), [2])

    def test_pruned_distance_against_exhaustive(self):
        source = [(i/3, math.sin(i)) for i in range(-12, 13)]
        target = [(i/5, 3*math.cos(i)) for i in range(-30, 31)]
        for segments in (False, True):
            expected = []
            for p in source:
                if segments:
                    ds = []
                    for a, b in zip(target, target[1:]):
                        dx, dy = b[0]-a[0], b[1]-a[1]
                        t = max(0, min(1, ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
                        ds.append(math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy))
                else:
                    ds = [math.dist(p, q) for q in target]
                expected.append(min(ds))
            for a, b in zip(expected, bk.distances(source, target, segments)):
                self.assertAlmostEqual(a, b, places=12)

    def test_golden_and_endpoints(self):
        self.assertAlmostEqual(bk.golden(lambda x: (x-.123)**2, -1, 1), 0, places=18)
        for u in (-360, -53, 0, 39, 360):
            for s in (0, bk.S):
                lo, hi = bk.envelope(u, s)
                a, c = 470/3, 276/5.6
                left = max(-2.8, (-1.5*a-u)/c)
                right = min(2.8, (1.5*a-u)/c)
                for i in range(2001):
                    p = left+(right-left)*i/2000
                    x = (u+c*p)/a
                    v = 573.5-23*x-117/5.6*p-1174*bk.wigner(x, p, s)
                    self.assertLessEqual(lo, v+1e-7)
                    self.assertGreaterEqual(hi, v-1e-7)

    def test_archived_two_exceedances(self):
        data = bk.read_archive()
        found = []
        for edge in ("top", "bottom"):
            rows = data["input", edge]
            a, b = [[(r[0], r[i]) for r in rows] for i in (1, 2)]
            for direction, source, target in (("paper_to_sim", a, b), ("sim_to_paper", b, a)):
                ds = bk.distances(source, target)
                found += [(edge, direction, p[0]) for p, d in zip(source, ds) if d > 12]
                for d, row in zip(ds, rows):
                    self.assertAlmostEqual(d, row[3 if direction == "paper_to_sim" else 4], places=10)
        self.assertEqual(found, [("top", "sim_to_paper", 39), ("bottom", "sim_to_paper", -53)])

    def test_output_and_coarse_convergence(self):
        # 完整六组双向；两级输出冒烟，不重复默认八倍加密预算。
        with tempfile.TemporaryDirectory() as work:
            path = Path(work)/"metrics.json"
            result = bk.run(path, levels=(1, 2))
            self.assertTrue(path.exists())
            self.assertTrue(path.with_name("comparison.csv").exists())
            self.assertFalse(result["physical_success"])
            self.assertLess(max(result["coarse_grid_max_delta_px"].values()), 1e-6)
            self.assertEqual(len(result["continuous_supplement"]), 6)


if __name__ == "__main__":
    unittest.main()
