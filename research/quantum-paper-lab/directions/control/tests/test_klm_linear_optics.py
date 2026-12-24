import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import klm_linear_optics as klm
import numpy as np


class KlmLinearOptics(unittest.TestCase):
    def test_ns_gate_matrix(self):
        # Eq. (9) is orthogonal; Eqs. (11)-(13) give lambda = (1/2, 1/2, -1/2)
        U = klm.klm_unitary()
        np.testing.assert_allclose(U.T @ U, np.eye(3), atol=1e-14)
        states = klm.fock_states(3, 3)
        F3 = klm.fock_transform_matrix(states, states, U)
        i3 = {s: i for i, s in enumerate(states)}
        lam = [F3[i3[(0, 1, 0)], i3[(0, 1, 0)]],
               F3[i3[(1, 1, 0)], i3[(1, 1, 0)]],
               F3[i3[(2, 1, 0)], i3[(2, 1, 0)]]]
        np.testing.assert_allclose([x.real for x in lam], [0.5, 0.5, -0.5], atol=1e-14)

    def test_fourier_shift_identity(self):
        # Sec. VI B: P_k F_{n+1} = F_{n+1} S_k (cyclic mode permutation before the Fourier)
        for n in range(1, 5):
            d = n + 1
            omega = np.exp(2j * math.pi / d)
            Fn = np.array([[omega ** (j * k) for k in range(d)] for j in range(d)]) / math.sqrt(d)
            for k in range(1, d):
                Pk = np.diag([omega ** (k * j) for j in range(d)])
                np.testing.assert_allclose(Pk @ Fn, np.roll(Fn, -k, axis=1), atol=1e-14)

    def test_bm1_teleportation(self):
        # Sec. VI A: partial Bell measurement teleports with probability 1/2
        s50 = (1.0 / math.sqrt(2.0)) * np.array([[1, 1], [1, -1]])
        U3 = np.eye(3)
        for a, m in enumerate((0, 1)):
            for b, q in enumerate((0, 1)):
                U3[m, q] = s50[a, b]
        st3 = klm.fock_states(3, 2)
        F_bm = klm.fock_transform_matrix(st3, st3, U3)
        ib = {s: i for i, s in enumerate(st3)}
        v = np.zeros(len(st3), dtype=complex)
        v[ib[(0, 0, 1)]] = 0.5
        v[ib[(0, 1, 0)]] = 0.5
        v[ib[(1, 0, 1)]] = 0.5
        v[ib[(1, 1, 0)]] = 0.5
        res = F_bm @ v
        branch10 = np.array([res[ib[(1, 0, 0)]], res[ib[(1, 0, 1)]]])
        branch01 = np.array([res[ib[(0, 1, 0)]], res[ib[(0, 1, 1)]]])
        succ = float(np.vdot(branch10, branch10).real + np.vdot(branch01, branch01).real)
        self.assertAlmostEqual(succ, 0.5, places=14)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = klm.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["ns_gate_max_err"], 1e-12)
            self.assertLess(res["csign_max_err"], 1e-12)
            self.assertLess(res["bm1_teleport_max_err"], 1e-12)
            self.assertTrue(all(t["fourier_shift_err"] < 1e-12 for t in res["near_deterministic_teleportation"]))
            self.assertTrue(all(b["state_max_err"] < 1e-10 and b["success_max_err"] < 1e-10
                                for b in res["bmN_explicit_simulation"]))
            self.assertTrue(all(abs(b["measured_success_prob"] - b["n"] / (b["n"] + 1.0)) < 1e-10
                                for b in res["bmN_explicit_simulation"]))


if __name__ == "__main__":
    unittest.main()
