import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lewenstein_entanglement_witnesses as lw


class LewensteinEntanglementWitnesses(unittest.TestCase):
    def test_eq24_partial_transpose_invariance(self):
        trho = lw.tilde_rho_b(0.5)
        self.assertLess(np.max(np.abs(lw.partial_transpose_b(trho) - trho)), 1e-14)
        self.assertLess(min(np.linalg.eigvalsh(trho)), 1e-14)
        self.assertLess(min(np.linalg.eigvalsh(lw.partial_transpose_b(trho))), 1e-14)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = lw.run(Path(tmp) / "metrics.json")
        self.assertTrue(res["paper_reproduced"])
        self.assertLess(res["max_ppt_violation"], 1e-10)
        self.assertLess(res["tilde_rho_symmetry_max_err"], 1e-12)
        self.assertGreater(res["min_separable_expectation"], 0.0)
        self.assertLess(res["witness_optimization"]["min_eig_W_opt"], -1e-3)
        for row in res["witness_construction"]:
            self.assertGreater(row["eps1"], 1e-4)
            self.assertLess(row["W1_detects"], 0.0)
            self.assertLess(row["choi_min_eig"], 0.0)


if __name__ == "__main__":
    unittest.main()
