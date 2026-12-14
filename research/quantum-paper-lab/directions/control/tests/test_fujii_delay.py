import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fujii_delay as d


class DelayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.rows = d.analyse()
        cls.trials = json.loads((d.ARCHIVE / "trials.json").read_text())["trials"]

    def test_roots_and_sets(self):
        self.assertEqual(sorted(d.roots(1, -3, 2)), [1., 2.])
        self.assertEqual(d.roots(0, 2, -1), [.5])
        self.assertEqual(d.roots(1, 0, 1), [])
        self.assertEqual(d.feasible([.25, .75],
                         lambda x: x <= .25 or x >= .75),
                         [[0., .25], [.75, 1.]])
        self.assertEqual(d.feasible([.5], lambda x: x == .5), [[.5, .5]])
        m = {"error": -.5, "slope": 1., "variance_mean": [0., 0., 0.]}
        self.assertEqual(d.point_constraint(m, 0), [[.5, .5]])

    def test_covariance(self):
        m = d.moments([3., 6., 9.], [2., 4., 6.], 0)
        self.assertEqual(m["variance_mean"], [4/3, 4/3, 1/3])
        for x in (0., .3, 1.):
            ys = [a+x*z for a, z in zip([1., 2., 3.], [2., 4., 6.])]
            mu = sum(ys)/3
            self.assertAlmostEqual(d.value(m["variance_mean"], x),
                                   sum((y-mu)**2 for y in ys)/6)

    def test_conflict(self):
        cs = [{"id": "a", "intervals": [[0., .2]]},
              {"id": "b", "intervals": [[.8, 1.]]},
              {"id": "c", "intervals": [[0., 1.]]}]
        self.assertEqual(d.conflict(cs), ["a", "b"])
        for g in self.data["groups"].values():
            self.assertEqual(g["intervals"], [])
        for task in self.data["results"].values():
            for c in task["curves"].values():
                core = [r for r in c["constraints"] if r["id"] in c["conflict"]]
                if core:
                    self.assertFalse(d.common(core))
                    for r in core:
                        self.assertTrue(d.common([s for s in core if s is not r]))

    def test_archive(self):
        self.assertLess(self.data["lambda1_max_abs_difference"], 1e-12)
        self.assertEqual(len(self.rows), 264)
        expected = {"STM": [[], [], [[.813016220199342, 1]], [], [], []],
                    "PC": [[], [[0, .118598628545759]],
                           [[0, .396716063211127]],
                           [[.038083721681970, .383451977522974]],
                           [[.065644799744764, .513026639955957]],
                           [[.025013045559557, .610900486473338]]]}
        for task, intervals in expected.items():
            for v, want in zip(d.VS, intervals):
                got = self.data["results"][task]["curves"]["V"+str(v)]["intervals"]
                self.assertEqual(len(got), len(want))
                for a, b in zip(got, want):
                    for x, y in zip(a, b):
                        self.assertAlmostEqual(x, y, places=12)

    def test_independent_grid(self):
        for task, (limit, allowance) in d.LIMITS.items():
            for v in d.VS:
                key = "V"+str(v)
                c = self.data["results"][task]["curves"][key]
                for x in (i/100 for i in range(101)):
                    errors, passed = [], True
                    for j, m in enumerate(c["moments"]):
                        ss = [t["rows"][j][key][task] for t in self.trials]
                        ys = [s["total"]-(1-x)*s["delay_zero"] for s in ss]
                        mu = math.fsum(ys)/20
                        se = math.sqrt(math.fsum((y-mu)**2 for y in ys)/380)
                        error = mu-m["paper"]
                        errors.append(error**2)
                        passed &= abs(error) <= allowance+3*se+d.EPS
                    passed &= math.sqrt(math.fsum(errors)/11) <= limit+d.EPS
                    self.assertEqual(bool(passed),
                                     any(a <= x <= b for a, b in c["intervals"]))


if __name__ == "__main__":
    unittest.main()
