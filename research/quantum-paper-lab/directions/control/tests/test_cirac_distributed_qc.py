import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cirac_distributed_qc as cq


class CiracDistributedQC(unittest.TestCase):
    def test_ideal_threshold_and_dephasing(self):
        self.assertEqual(cq.exact_n_min_ideal(100.0, 10.0, 1.0), 11)
        self.assertEqual(cq.exact_n_min_ideal(1000.0, 10.0, 1.0), 93)
        r1 = cq.r1_dephasing(math.pi / 2, 0.0, 4, 0.05, 1e-2)
        r2 = cq.r2_dephasing(math.pi / 8, 0.0, 4, 1.0, 0.05, 1e-2)
        self.assertAlmostEqual((r2 / r1) / ((1.0 / (4 * 1e-2) ** 2) / (1.0 / (4 * 1e-2 ** 2))), math.exp(0.1 * 3), places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = cq.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertEqual(res["purification_scheme1"][0], 23)
            self.assertEqual(res["purification_scheme1"][1], 71)


if __name__ == "__main__":
    unittest.main()
