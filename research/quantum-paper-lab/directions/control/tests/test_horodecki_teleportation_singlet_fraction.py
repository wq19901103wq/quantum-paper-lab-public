import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import horodecki_teleportation_singlet_fraction as ht


class HorodeckiTeleportationSingletFraction(unittest.TestCase):
    def test_sec7_quasi_distillable_sigma_F(self):
        # Paper filter A_n x B_n on sigma_F: exact closed forms, F -> 1, p -> 0.
        F0 = 0.6
        _, psi3 = ht.p_plus(3)
        sig = ht.sigma_F_state(F0)
        for n in (2, 5, 50):
            A, B = ht.paper_AB_filter(n)
            f_out, p_s = ht.conclusive_fraction(sig, A, B, psi3)
            f_closed = F0 / (F0 + (1.0 - F0) / n ** 2)
            p_closed = (F0 + (1.0 - F0) / n ** 2) / n ** 2
            self.assertAlmostEqual(f_out, f_closed, places=12)
            self.assertAlmostEqual(p_s, p_closed, places=12)
        # the same family drives the threshold state to zero
        rho_thr = ht.rho_F_state(F0)
        A, B = ht.paper_AB_filter(50)
        f_out, _ = ht.conclusive_fraction(rho_thr, A, B, psi3)
        self.assertLess(f_out, 0.01)

    def test_sec7_threshold_optimization(self):
        # Multi-start filter optimization must stay strictly below 1 (threshold)
        # and the paired near-singular starts must find the constructive 2/3
        # filter A=diag(eps,1,0), B=diag(1,eps,0).
        rho_thr = ht.rho_F_state(0.6)
        best, _, _ = ht.optimize_conclusive_fraction(rho_thr, d=3, seed=105,
                                                     general_starts=4, maxiter_general=1500)
        self.assertGreaterEqual(best, 2.0 / 3.0 - 1e-6)
        self.assertLess(best, 0.99)
        # regression: the constructive paired filter reaches the 2/3 limit
        _, psi3 = ht.p_plus(3)
        eps = 1e-3
        A = np.diag([eps, 1.0, 0.0])
        B = np.diag([1.0, eps, 0.0])
        f_out, p_s = ht.conclusive_fraction(rho_thr, A, B, psi3)
        f_constructive = 4 * 0.6 / (3 * (2 * 0.6 + 0.4 * eps ** 2))
        self.assertAlmostEqual(f_out, f_constructive, places=6)
        self.assertLess(p_s, 1e-5)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ht.run(Path(tmp) / "metrics.json")
        self.assertTrue(res["paper_reproduced"])
        self.assertTrue(all(res["local_checks"].values()))
        self.assertLess(res["isotropic_channel_max_diff"], 1e-12)
        self.assertAlmostEqual(res["classical_teleportation_fidelity"]["2"], 2.0 / 3.0, places=12)
        for row in res["bound_entangled_checks"]:
            self.assertAlmostEqual(row["min_PT_eig"], 0.0, places=10)
            self.assertTrue(row["values_are_upper_bounds"])
            self.assertAlmostEqual(row["embedded_bell_overlap"], 2*row["b"] / (7*row["b"] + 1), places=12)
            self.assertLessEqual(row["f_max"], row["classical_f"] + 1e-12)
        for row in res["conclusive_filter"]:
            self.assertAlmostEqual(row["p_succ"], row["p_formula"], places=12)
            self.assertAlmostEqual(row["F_filt"], 1.0, places=10)
            self.assertAlmostEqual(row["f_filt"], 1.0, places=10)

        quasi = res["quasidistillation"]
        for low, high in zip(quasi, quasi[1:]):
            self.assertLess(low["F_filt"], high["F_filt"])
            self.assertGreater(low["p_succ"], high["p_succ"])

    def test_bell_phase_in_filter_branch(self):
        for sign, expected in ((1, 1.0), (-1, 0.0)):
            v = np.array([1, 0, 0, sign]) / np.sqrt(2)
            probability, fraction = ht.filter_branch(np.outer(v, v), np.eye(4))
            self.assertAlmostEqual(probability, 1, places=12)
            self.assertAlmostEqual(fraction, expected, places=12)

    def test_positive_correlation_determinant(self):
        # The normalized symmetric projector is separable and has T = I/3.
        swap = np.eye(4)[[0, 2, 1, 3]]
        fraction, _ = ht.horodecki_2qubit_fmax((np.eye(4) + swap) / 6)
        self.assertAlmostEqual(fraction, 1/3, places=12)
        with self.assertRaises(ValueError):
            ht.horodecki_2qubit_fmax(ht.horodecki_ppt_bound_entangled(0.5))


if __name__ == "__main__":
    unittest.main()
