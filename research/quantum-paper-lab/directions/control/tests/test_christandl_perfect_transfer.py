import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import christandl_perfect_transfer as cpt
import numpy as np


class ChristandlPerfectTransfer(unittest.TestCase):
    def test_uniform_chain_sine_sum(self):
        for N in (2, 3, 5, 8):
            H = cpt.uniform_chain_hamiltonian(N)
            for t in (0.0, 0.37, 1.2):
                self.assertLess(abs(abs(cpt.uniform_chain_amplitude(N, t)) ** 2 - cpt.transfer_prob(H, t)), 1e-12)
        self.assertGreater(cpt.transfer_prob(cpt.uniform_chain_hamiltonian(2), math.pi / 2.0), 1.0 - 1e-13)
        self.assertGreater(cpt.transfer_prob(cpt.uniform_chain_hamiltonian(3), math.pi / math.sqrt(2.0)), 1.0 - 1e-13)

    def test_engineered_and_hypercube(self):
        for N in (4, 6, 12):
            H = cpt.engineered_chain_hamiltonian(N, lam=2.0)
            self.assertAlmostEqual(cpt.transfer_prob(H, math.pi / 2.0), 1.0, places=12)
            w = np.linalg.eigvalsh(H)
            expected = np.arange(-(N - 1) / 2.0, (N - 1) / 2.0 + 0.1, 1.0) * 2.0
            np.testing.assert_allclose(w, expected, atol=1e-12)
        for d in (1, 3, 5):
            A = cpt.hypercube_adjacency(d)
            np.testing.assert_allclose(cpt.column_projection(A, d), cpt.engineered_chain_hamiltonian(d + 1, lam=2.0), atol=1e-12)
            self.assertAlmostEqual(cpt.transfer_prob(A, math.pi / 2.0), 1.0, places=12)

    def test_two_link_product_uses_independent_graph_evolution(self):
        for d in (1, 2, 3):
            H = cpt.path3_product_adjacency(d)
            t = math.pi / math.sqrt(2.0)
            expected = math.sin(t / math.sqrt(2.0)) ** (4 * d)
            self.assertAlmostEqual(cpt.transfer_prob(H, t), expected, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = cpt.run(Path(tmp)/"metrics.json")
            self.assertTrue(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
