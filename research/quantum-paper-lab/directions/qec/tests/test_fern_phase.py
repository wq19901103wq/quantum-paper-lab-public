import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_phase as fp


class FernPhaseTests(unittest.TestCase):
    def test_eight_syndromes_normalize(self):
        rows = fp.posterior(0.1)
        self.assertEqual(len(rows), 8)
        self.assertAlmostEqual(sum(w for w, _ in rows), 1.0, places=14)
        self.assertTrue(all(0 <= q <= 1 for _, q in rows))

    def test_physical_entropy_models_differ(self):
        result = fp.calculate()
        a, b, first, second = result["comparisons"]
        self.assertAlmostEqual(b["value"], 2 * a["value"], places=14)
        self.assertTrue(all(x["within"] for x in (a, b, first, second)))
        self.assertIsNone(result["pure_phase_limit_percent"])
        self.assertEqual(len(result["finite_H_half_diagnostic"]), 8)

    def test_rounded_constraints(self):
        lo, hi = fp.joint_interval()
        self.assertLessEqual(lo, 10.963)
        self.assertGreaterEqual(hi, 10.963)
        for p in (lo, hi):
            self.assertLessEqual(abs(p - 10.963), fp.TOL_P + 1e-12)
            for n in (1, 2):
                self.assertLessEqual(abs(n * fp.h2(p / 100) - n * 0.4988), fp.TOL_H + 1e-12)
        self.assertAlmostEqual(fp.axis_entropy(.5), 1)

    def test_root_order(self):
        self.assertAlmostEqual(100*fp.root(0.5), 10.94286393445, places=8)


if __name__ == "__main__":
    unittest.main()
