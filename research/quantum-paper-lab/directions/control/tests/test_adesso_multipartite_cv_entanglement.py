import math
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
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(res["hierarchy_monotone_1xK"])
            self.assertTrue(res["E_1xN_independent_of_N"])


if __name__ == "__main__":
    unittest.main()
