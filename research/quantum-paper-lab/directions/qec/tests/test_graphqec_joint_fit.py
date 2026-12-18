import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_joint_fit as g
from graphqec_pooled_fit import EXTRA, grids
from graphqec_d5 import read


class JointFitTests(unittest.TestCase):
    def test_hypergeometric_support_normalizes_and_respects_bounds(self):
        lo, cdf = g.hypergeom_cdf(7, 10, 12)
        self.assertEqual(lo, 0)
        self.assertEqual(cdf[-1], 1.0)
        self.assertTrue(all(a <= b for a, b in zip(cdf, cdf[1:])))
        for n, a, b in [(7, 10, 12), (8, 6, 4), (0, 1, 2), (6, 4, 2)]:
            low, values = g.hypergeom_cdf(n, a, b)
            acc = 0
            for j, cum in enumerate(values, low):
                acc += math.comb(a, j) * math.comb(b, n - j)
                self.assertAlmostEqual(cum, acc / math.comb(a + b, n))
        rng = __import__("random").Random(4)
        draws = [g.draw_support(rng, (lo, cdf)) for _ in range(100)]
        self.assertTrue(all(0 <= k <= 7 for k in draws))

    def test_diagnostic_is_reproducible_and_keeps_invalid_count(self):
        series = grids(read(EXTRA))
        a = g.conditional_diagnostic(series, 8, 73)
        b = g.conditional_diagnostic(series, 8, 73)
        self.assertEqual(a, b)
        self.assertEqual(a["valid_replicates"] + a["invalid_replicates"], 8)
        self.assertGreaterEqual(a["valid_replicates"], 1)
        self.assertTrue(math.isfinite(a["monte_carlo_se"]))
        self.assertEqual(
            len([r for r in series["author"] if r["p"] <= g.FIT_LIMIT]), 40
        )


if __name__ == "__main__":
    unittest.main()
