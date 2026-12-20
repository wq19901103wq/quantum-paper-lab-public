import math
from pathlib import Path
import sys
import tempfile
import unittest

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


if __name__ == "__main__":
    unittest.main()
