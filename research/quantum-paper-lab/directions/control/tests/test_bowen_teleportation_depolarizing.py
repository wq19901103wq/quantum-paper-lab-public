import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bowen_teleportation_depolarizing as btb
import numpy as np


class BowenTeleportationDepolarizing(unittest.TestCase):
    def test_bell_probabilities_sum_to_one(self):
        rng = np.random.default_rng(0)
        for _ in range(10):
            g = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
            r = g @ g.conj().T
            r /= np.trace(r)
            self.assertAlmostEqual(float(np.sum(btb.bell_probabilities(r))), 1.0, places=12)

    def test_channel_identity_on_bell_state(self):
        # Perfect resource chi = |Psi+><Psi+| gives the identity channel (Eq. 1 with p = (1,0,0,0))
        psi0 = np.array([1.0, 0.0], dtype=complex)
        rho_in = np.outer(psi0, psi0.conj())
        out = btb.depolarizing_output(rho_in, [1.0, 0, 0, 0])
        np.testing.assert_allclose(out, rho_in, atol=1e-14)
        sim = btb.simulate_teleportation_circuit(rho_in, btb.BELLS[0])
        np.testing.assert_allclose(sim, rho_in, atol=1e-12)

    def test_separable_bounds(self):
        # Eq. (24): separable resources satisfy 1 <= -log2(max Bell overlap) <= 2 bits
        for chi in (np.eye(4) / 4.0, np.diag([0.5, 0.5, 0.0, 0.0]).astype(complex)):
            p = btb.bell_probabilities(chi)
            s = -math.log2(float(np.max(p)))
            self.assertGreaterEqual(s, 1.0 - 1e-12)
            self.assertLessEqual(s, 2.0 + 1e-12)

    def test_weyl_operators(self):
        ops = btb.weyl_operators(3)
        self.assertEqual(len(ops), 9)
        for u in ops:
            np.testing.assert_allclose(u.conj().T @ u, np.eye(3), atol=1e-14)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = btb.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["eq1_circuit_max_err"], 1e-12)
            self.assertLess(res["separable_relative_entropy_violation"], 1e-10)
            self.assertLess(res["weyl_d3_spectrum_max_err"], 1e-12)
            self.assertLess(res["eq22_singlet_relent_max_err"], 1e-10)
            # Eq. (25) holds for the Haar-averaged quantities of the paper
            self.assertLess(res["eq25_capacity_bound"]["max_violation_avg"], 1e-4)
            # the paper's per-input premise is false (documented counterexample)
            self.assertGreater(res["eq25_per_input_counterexample"]["violation"], 0.3)


if __name__ == "__main__":
    unittest.main()
