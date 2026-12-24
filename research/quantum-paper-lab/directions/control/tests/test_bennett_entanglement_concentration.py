import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bennett_entanglement_concentration as bec
import numpy as np


class BennettEntanglementConcentration(unittest.TestCase):
    def test_binomial_probabilities(self):
        # Eq. (6): p_k = C(n,k) c^{2(n-k)} s^{2k} sums to one and matches the analytic grid
        for n in (2, 4, 8):
            for c2 in (0.1, 0.3, 0.5, 0.9):
                p = bec.binomial_probs(n, c2)
                self.assertAlmostEqual(float(np.sum(p)), 1.0, places=12)
                k = np.arange(n + 1)
                direct = np.array([math.comb(n, int(i)) * c2 ** (n - i) * (1 - c2) ** i for i in k])
                np.testing.assert_allclose(p, direct, atol=1e-12)

    def test_schmidt_projection_statevector(self):
        # Eq. (8): residual states are maximally entangled in a C(n,k)-dimensional subspace
        res = bec.simulate_schmidt_projection(2, math.pi / 8)
        for item in res:
            self.assertAlmostEqual(item["residual_max_eig"], 1.0 / item["dim"], places=12)
            self.assertAlmostEqual(item["residual_min_eig"], 1.0 / item["dim"], places=12)
        self.assertAlmostEqual(sum(r["prob"] for r in res), 1.0, places=12)

    def test_procrustean_and_ordering(self):
        # Procrustean yield 2 min(c^2, s^2); asymptotic ordering E >= n=32 >= 8 >= 4 >= 2
        for c2 in (0.1, 0.25, 0.5, 0.75, 0.9):
            self.assertAlmostEqual(bec.procrustean_yield(c2), 2 * min(c2, 1 - c2), places=15)
            self.assertGreaterEqual(bec.entropy_ebits(c2) + 1e-12, bec.schmidt_yield(32, c2))
            self.assertGreaterEqual(bec.schmidt_yield(32, c2) + 1e-12, bec.schmidt_yield(8, c2))
            self.assertGreaterEqual(bec.schmidt_yield(8, c2) + 1e-12, bec.schmidt_yield(4, c2))
            self.assertGreaterEqual(bec.schmidt_yield(4, c2) + 1e-12, bec.schmidt_yield(2, c2))
        # n=2 peak yield is exactly 1/4 at c^2 = 1/2 (Fig. 1 reading 0.25)
        self.assertAlmostEqual(bec.schmidt_yield(2, 0.5), 0.25, places=15)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = bec.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(res["yield_ordering_e_ge_n32_ge_n8_ge_n4_ge_n2"])
            self.assertTrue(res["fig1_schmidt_below_procrustean_everywhere"]["2"])
            self.assertTrue(res["fig1_schmidt_below_procrustean_everywhere"]["4"])
            self.assertFalse(res["fig1_schmidt_below_procrustean_everywhere"]["8"])
            self.assertFalse(res["fig1_schmidt_below_procrustean_everywhere"]["32"])
            self.assertEqual(res["fig1_procrustean_crossing_count"], {"2": 0, "4": 0, "8": 2, "32": 2})


if __name__ == "__main__":
    unittest.main()
