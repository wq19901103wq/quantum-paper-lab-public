import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import christandl_arbitrary_transfer as ct


class ChristandlArbitraryTransfer(unittest.TestCase):
    def test_two_link_hypercube_pst_and_classical_time(self):
        A2 = ct.cartesian_power_p3(2)
        self.assertEqual(A2.shape, (9, 9))
        self.assertAlmostEqual(ct.antipodal_transfer_prob(A2, math.pi / math.sqrt(2)), 1.0, places=12)
        self.assertAlmostEqual(ct.classical_hitting_time_exact(1), 4.0, places=10)
        self.assertAlmostEqual(ct.classical_hitting_time_exact(2), 18.0, places=8)
        self.assertGreater(ct.classical_hitting_time_exact(2), 2 * 2 - 2 + 4.0 / 3.0 * 9.0 - 1e-8)

    def test_engineered_chain_and_irrationality(self):
        for nc in (2, 3, 4, 6, 10):
            import numpy as np
            j = np.sqrt(np.arange(1, nc) * (nc - np.arange(1, nc)))
            h = np.diag(j, 1) + np.diag(j, -1)
            self.assertAlmostEqual(ct.antipodal_transfer_prob(h, math.pi / 2), 1.0, places=12)
        self.assertAlmostEqual(math.cos(2 * math.pi / 5) / math.cos(math.pi / 5), (3.0 - math.sqrt(5)) / 2.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ct.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
