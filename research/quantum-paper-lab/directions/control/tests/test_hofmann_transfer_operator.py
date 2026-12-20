import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import hofmann_transfer_operator as ht


class HofmannTransferOperator(unittest.TestCase):
    def test_completeness_and_fidelity(self):
        # q=0 gives classical heterodyne limit F=1/2; q->1 approaches unity
        self.assertAlmostEqual(ht.avg_fidelity_coherent(0.0), 0.5, places=9)
        self.assertAlmostEqual(ht.avg_fidelity_coherent(0.5), 0.75, places=6)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ht.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(all(res["checks"].values()))
            self.assertLess(res["eq13_coherent_representation_max_diff"], 1e-9)
            self.assertLess(res["eq18_eight_port_basis_max_diff"], 1e-9)
            self.assertLess(res["eq18_phase_modulus_diff"], 1e-9)
            for row in res["coherent_fidelity_information"]:
                self.assertAlmostEqual(row["F_av"], (1.0 + row["q"]) / 2.0, delta=1e-9)


if __name__ == "__main__":
    unittest.main()
