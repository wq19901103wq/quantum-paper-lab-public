from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import glancy_knill_gkp as gk


class GlancyKnillGKP(unittest.TestCase):
    def test_no_error_at_paper_points(self):
        self.assertAlmostEqual(gk.p_no_error(0.214, 0.214, n_leg=50), 0.9, delta=0.002)
        self.assertAlmostEqual(gk.p_no_error(0.149, 0.149, n_leg=80), 0.99, delta=0.001)
        self.assertTrue(gk.check_circuit_rule())

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = gk.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertAlmostEqual(res["root_P_no_error_0_99"]["mean_n_exact"], 22.1, delta=0.05)
            self.assertFalse(res["at_paper_Delta_0_149"]["photons_match_if_rounded_first"])
            self.assertTrue(res["milestones"]["probability_integrals_match"])
            self.assertAlmostEqual(res["root_P_no_error_0_9"]["mean_n_exact"], 10.4, delta=0.05)
            self.assertAlmostEqual(res["root_P_no_error_0_99"]["Delta_k"], 0.149, delta=0.001)


if __name__ == "__main__":
    unittest.main()
