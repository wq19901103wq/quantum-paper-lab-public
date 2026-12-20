import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fiurasek_gaussian_cp_maps as fg


class FiurasekGaussianCPMaps(unittest.TestCase):
    def test_schur_complement_physical(self):
        chi = fg.tmsv_cm(0.7)
        g_in = 0.6 * np.eye(2)
        g_out, _ = fg.schur_output_cm(chi, g_in)
        self.assertGreaterEqual(fg.sympl_min_eig(g_out), 0.5 - 1e-10)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = fg.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["choi_squeezing_vs_direct_max_diff"], 1e-10)


if __name__ == "__main__":
    unittest.main()
