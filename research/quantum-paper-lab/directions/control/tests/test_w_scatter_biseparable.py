"""Run from any directory: python3 -B /path/to/this_file.py."""
import importlib.util
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/w_scatter_biseparable.py"
spec = importlib.util.spec_from_file_location("scatter", SCRIPT)
scatter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scatter)


class ScatterTests(unittest.TestCase):
    def test_tensor_all_sectors(self):
        x, y = .2, .3
        state = scatter.tensor([math.sqrt(1-x), math.sqrt(x)],
                               [math.sqrt(1-y), 0, math.sqrt(y), 0], (2,))
        self.assertAlmostEqual(sum(abs(z)**2 for z in state), 1)
        obs = scatter.observe(state)
        self.assertAlmostEqual(obs["p"], (1-x)*(1-y))
        self.assertAlmostEqual(obs["q"], x*(1-y)+y*(1-x))
        self.assertAlmostEqual(obs["r"], x*y)
        self.assertAlmostEqual(abs(state[(1 << 2) | (1 << 1)])**2, x*y)

    def test_q_weighted_mixture_not_average_variance(self):
        left = dict(p=.8, q=.2, r=0, projections=[.2, 0, 0, 0])
        right = dict(p=.2, q=.8, r=0, projections=[0, .8, 0, 0])
        obs = scatter.mix(left, right, .5)
        self.assertAlmostEqual(scatter.delta(obs["projections"], obs["q"]), .32)
        self.assertEqual(scatter.delta(left["projections"], .2), 0)
        self.assertEqual(scatter.delta(right["projections"], .8), 0)

    def test_complex_projection(self):
        state = [0j]*16
        state[1], state[2] = 1/math.sqrt(2), 1j/math.sqrt(2)
        obs = scatter.observe(state)
        for v in obs["projections"]:
            self.assertAlmostEqual(v, .25)
        self.assertAlmostEqual(scatter.delta(obs["projections"], obs["q"]), .75)

    def test_constructed_extremal_families(self):
        # Equal real within-block amplitudes attain the existing boundary.
        for q in (.1, .4, .7, .9):
            for cut, n in (("2+2", 2), ("1+3", 1)):
                x = .01
                y = (q-x)/(1-2*x)
                if y > 1:
                    continue
                a = [math.sqrt(1-x)] + [math.sqrt(x/n)]*n
                b = [math.sqrt(1-y)] + [math.sqrt(y/(4-n))]*(4-n)
                obs = scatter.observe(scatter.tensor(a, b, tuple(range(n))))
                actual = scatter.delta(obs["projections"], obs["q"])
                if cut == "2+2":
                    self.assertAlmostEqual(actual, .5-2*obs["r"]*obs["p"]/q**2)
                self.assertGreaterEqual(actual+1e-12, scatter.boundary.value(q, obs["r"], cut))

    def test_sampler_normalization_and_q(self):
        rng = random.Random(scatter.SEED)
        for _, q, cut in scatter.FIGURES:
            for factory in (scatter.pure, scatter.mixed):
                for _ in range(100):
                    obs = factory(rng, q, cut)
                    self.assertAlmostEqual(obs["p"]+obs["q"]+obs["r"], 1)
                    self.assertLess(abs(obs["q"]-q), 1e-10)
                    self.assertAlmostEqual(sum(obs["projections"]), obs["q"])

    def test_failures_preserved_and_uncovered_not_extrapolated(self):
        fake = dict(p=.899, q=.1, r=.001, projections=[.1, 0, 0, 0])
        result = scatter.summarize([fake]*110, .1, "2+2", [])
        self.assertEqual(result["failure_count"], 110)
        self.assertEqual(len(result["failures"]), 110)
        high = dict(p=.001, q=.1, r=.899, projections=[.025]*4)
        result = scatter.summarize([high], .1, "2+2", [])
        self.assertEqual(result["theory_uncovered"], 1)
        self.assertIsNone(result["representatives"][0]["theoretical_bound"])

    def test_seed_reproducible(self):
        self.assertEqual(scatter.run(12), scatter.run(12))

    def test_default_cli_from_other_directory(self):
        proc = subprocess.run([sys.executable, "-B", str(SCRIPT)],
                              cwd=SCRIPT.anchor, check=True, capture_output=True, text=True)
        result = json.loads(proc.stdout)
        self.assertEqual(result["seed"], 20261214)
        self.assertEqual(result["total_samples"], 10000)
        for fig in result["figures"].values():
            self.assertLessEqual(sum(len(fig[k]["representatives"]) for k in ("pure", "mixed")), 100)
            for kind in ("pure", "mixed"):
                s = fig[kind]
                self.assertEqual(s["count"], 1000)
                self.assertLessEqual(s["max_q_error"], 1e-10)
                self.assertEqual(s["theory_checked"]+s["theory_uncovered"], 1000)
                self.assertEqual(s["failure_count"], 0)


if __name__ == "__main__":
    unittest.main()
