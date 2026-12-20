from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duer_vidal_cirac_ghz_w as dv


class DuerVidalCiracGhzW(unittest.TestCase):
    def test_ghz_vs_w_measures(self):
        self.assertAlmostEqual(dv.three_tangle(dv.GHZ), 1.0, places=12)
        self.assertAlmostEqual(dv.three_tangle(dv.W), 0.0, places=12)
        rho_w12 = dv.reduced_two_qubit(dv.W, (0, 1))
        self.assertAlmostEqual(dv.concurrence_2q(rho_w12), 2.0 / 3.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dv.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
