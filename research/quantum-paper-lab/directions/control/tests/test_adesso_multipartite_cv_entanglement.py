from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adesso_multipartite_cv_entanglement as am


class AdessoMultipartiteCV(unittest.TestCase):
    def test_pure_ghz_symplectic_spectrum(self):
        b = 1.5
        e1, e2 = am.ghz_block_params(b, 5)
        import numpy as np
        sig = np.block([[b * np.eye(2) if i == j else np.diag([e1, e2]) for j in range(5)] for i in range(5)])
        ev = am.sympl_eigs(sig)
        self.assertAlmostEqual(float(ev[-1]), 1.0, places=8)
        self.assertAlmostEqual(float(ev[-2]), 1.0, places=8)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = am.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertIn("Fig. 1", res["unchecked_paper_targets"])
            self.assertTrue(res["analytic_vs_direct_ok"])
            self.assertLess(res["analytic_vs_direct_max_diff"], 1e-9)
            self.assertTrue(res["infinite_squeezing_bound_ok"])
            self.assertTrue(res["fig2_trends_ok"])
            endpoint = next(row for row in res["fig2_scaling"] if row["N_modes"] == 12)
            self.assertAlmostEqual(endpoint["E_1x1"], 0.085729, places=6)
            self.assertAlmostEqual(endpoint["E_1xNm1"], 0.601671, places=6)
            self.assertAlmostEqual(res["E_1xN_at_b1_5"], 0.962424, places=6)
            self.assertTrue(res["hierarchy_monotone_1xK"])
            self.assertTrue(res["E_1xN_independent_of_N"])


if __name__ == "__main__":
    unittest.main()
