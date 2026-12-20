import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vidal_werner_negativity as vw


class VidalWernerNegativity(unittest.TestCase):
    def test_bell_state_negativity(self):
        bell = vw.np.array([0, 1, -1, 0], dtype=complex) / math.sqrt(2)
        rho = vw.np.outer(bell, bell.conj())
        self.assertAlmostEqual(vw.negativity(rho, 2, 2), 0.5, places=12)
        self.assertAlmostEqual(vw.log_negativity(rho, 2, 2), 1.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = vw.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["isotropic_max_diff"], 1e-9)
            self.assertTrue(res["gaussian_pt_spectrum_ok"])
            rows = res["gaussian_samples"]
            self.assertEqual([row["r"] for row in rows], [0.2, 0.6, 1.0])
            for row in rows:
                self.assertLess(row["pt_spectrum_max_diff"], 1e-9)
                self.assertLess(row["E_N_abs_diff"], 1e-9)
            self.assertAlmostEqual(rows[1]["pt_min_nu"], 0.255418, places=6)
            self.assertAlmostEqual(rows[1]["E_N_gauss"], 0.969068, places=6)

    def test_gaussian_mismatch_blocks_full_reproduction(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(vw.np.linalg, "eigvals", return_value=vw.np.ones(4)):
                res = vw.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["gaussian_pt_spectrum_ok"])
            self.assertFalse(res["paper_reproduced"])
            self.assertLess(res["pure_state_max_diff"], 1e-9)


if __name__ == "__main__":
    unittest.main()
