import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ppo_sampling as sampling
from ppo_exact import brute_bfs, exact_stats


class SamplingTests(unittest.TestCase):
    def test_exhaustive_mgf(self):
        n, p = 10, 0.6
        dist = brute_bfs(n)
        for t in (-0.01, 0.0, 0.007, 0.02):
            expected = math.fsum(p**s.bit_count() * (1-p)**(n-s.bit_count())
                                 * math.exp(t*d) for s, d in dist.items())
            self.assertAlmostEqual(sampling.reachable_mgf(n, t), expected, places=11)

    def test_mass_and_moments_all_sizes(self):
        for n in (10, 20, 50, 60, 70, 80, 90, 100, 200, 300):
            stats = exact_stats(n)
            self.assertAlmostEqual(sampling.reachable_mgf(n, 0),
                                   stats["reachable_rate"], places=11)
            for conditional in (False, True):
                h = 1e-4 / max(1, stats["succ_mean"])
                zero = sampling.mgf(n, 0, conditional)
                plus = sampling.mgf(n, h, conditional)
                minus = sampling.mgf(n, -h, conditional)
                mean = (plus-minus)/(2*h)
                second = (plus+minus-2*zero)/h**2
                prefix = "succ" if conditional else "all"
                expected_mean = stats[prefix+"_mean"]
                expected_second = stats[prefix+"_std"]**2 + expected_mean**2
                self.assertAlmostEqual(zero, 1, places=11)
                self.assertLess(abs(mean/expected_mean-1), 2e-5)
                self.assertLess(abs(second/expected_second-1), 2e-5)

    def test_bounds_and_rounding(self):
        self.assertEqual(sampling.chernoff(50, 0)["upper_bound"], 1)
        conservative = sampling.chernoff(50, 74.5)["upper_bound"]
        unrounded = sampling.chernoff(50, 75)["upper_bound"]
        self.assertGreaterEqual(conservative, unrounded)
        self.assertGreater(conservative, 0)
        self.assertLess(conservative, 1)
        self.assertGreaterEqual(sampling.chernoff(50, 74.5, True)["upper_bound"],
                                conservative)


if __name__ == "__main__":
    unittest.main()
