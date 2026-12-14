"""Independent constraint tests for the BDSW p. 16 numerical minimization.

These verify that `bdsw_minimize.evaluate()` really returns four equal-weight
normalized pure states whose mixture is exactly W_{5/8}, that the average
reduced entropy agrees with the exact lower bound E_F(W_{5/8}) =
H((4+sqrt(15))/8) to 1e-9, that each entropy lies outside the
0.117 +/- 0.0005 interval, and that the solver budget/seed bookkeeping is honest.
"""
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import numpy as np

import bbpssw
import bdsw_minimize as bm


def _reduced_entropy_partial_trace(psi):
    """Independent per-state entanglement via a 2x2 partial-trace eigensolve."""
    rho4 = np.outer(psi, psi.conj()).reshape(2, 2, 2, 2)
    rho_a = np.einsum('abcb->ac', rho4)
    eigs = np.linalg.eigvalsh(rho_a)
    eigs = eigs[eigs > 1e-15]
    return float(-np.sum(eigs * np.log2(eigs)))


def _restore_states(r):
    real, imag = r["state_real"], r["state_imag"]
    return np.array([[complex(re_, im_) for re_, im_ in zip(real[i], imag[i])]
                     for i in range(4)], dtype=complex).T


class BDSWMinimizeTest(unittest.TestCase):
    def test_analytic_reference_independent(self):
        # Exact closed form for a Bell-diagonal state with concurrence 1/4.
        z = (4.0 + math.sqrt(15.0)) / 8.0
        ref = -z * math.log2(z) - (1.0 - z) * math.log2(1.0 - z)
        self.assertAlmostEqual(bm.ANALYTIC_REF, ref, places=14)
        self.assertAlmostEqual(bm.ANALYTIC_REF, 0.1176188737709178, places=14)
        self.assertAlmostEqual(bm._CONCURRENCE, 0.25, places=14)

    def test_target_state_is_werner_5_8(self):
        w = bm.W_TARGET
        np.testing.assert_allclose(w, w.conj().T, atol=1e-15)
        self.assertAlmostEqual(np.trace(w).real, 1.0, places=14)
        for name, bell in zip(("singlet", "phi+", "phi-", "psi+"),
                              (bbpssw.SINGLET, bbpssw.PHIP, bbpssw.PHIM, bbpssw.PSIP)):
            weight = np.vdot(bell, w @ bell).real
            expected = 5.0 / 8.0 if name == "singlet" else (1.0 - 5.0 / 8.0) / 3.0
            self.assertAlmostEqual(weight, expected, places=14, msg=name)
        # matches the legacy repo definition
        np.testing.assert_allclose(w, bbpssw.werner(5.0 / 8.0), atol=1e-14)

    def test_parameterization_keeps_mixture_and_covers_valid_ensembles(self):
        # (a) For any x, decomposing via sqrt(4W) exp(K(x)) keeps M M^+ = 4W
        # (the mixture is exactly W whenever the four column norms are 1).
        x0 = bm.generate_starts(bm.SEED, 1)[0]
        m, norms_sq, phi = bm.decompose(x0)
        np.testing.assert_allclose(m @ m.conj().T, 4.0 * bm.W_TARGET, atol=1e-12)
        self.assertAlmostEqual(float(norms_sq.sum()), 4.0, places=12)
        self.assertLessEqual(bm.normalization_error(phi), 1e-12)  # phi is unit
        # Independent column normalization alone generally changes the mixture.
        self.assertGreater(bm.mixing_error(phi), 1e-5)

        # (b) A known valid equal-weight ensemble (the legacy analytic one)
        # must be recoverable in polar form, i.e. U = R^-1 M is unitary.
        f = 5.0 / 8.0
        cols = []
        for a in (-1, 1):
            for b in (-1, 1):
                psi = (math.sqrt(f) * bbpssw.SINGLET
                       + math.sqrt((1 - f) / 3)
                       * (a * bbpssw.PSIP + b * bbpssw.PHIM
                          + 1j * a * b * bbpssw.PHIP))
                cols.append(psi)
        m_ana = np.stack(cols, axis=1)
        np.testing.assert_allclose(np.diag(m_ana.conj().T @ m_ana).real,
                                   np.ones(4), atol=1e-14)
        np.testing.assert_allclose(m_ana @ m_ana.conj().T,
                                   bm._R @ bm._R, atol=1e-12)
        u = np.linalg.solve(bm._R, m_ana)  # R^{-1} M
        np.testing.assert_allclose(u @ u.conj().T, np.eye(4), atol=1e-11)

    def test_starts_reproducible(self):
        a = bm.generate_starts(bm.SEED, bm.N_STARTS)
        b = bm.generate_starts(bm.SEED, bm.N_STARTS)
        self.assertEqual(len(a), 16)
        for xa, xb in zip(a, b):
            np.testing.assert_array_equal(xa, xb)

    def test_evaluate_output_and_constraints(self):
        out = bm.evaluate()
        # ---- honest bookkeeping ----
        self.assertEqual(out["n_starts"], 16)
        self.assertEqual(out["seed"], 20261214)
        self.assertEqual(out["max_iter_per_start"], 500)
        self.assertEqual(len(out["runs"]), 16)
        for run in out["runs"]:
            self.assertLessEqual(run["solver_nit"], 500)
        json.dumps(out, allow_nan=False)  # must be JSON-serializable

        # ---- selected best shows the best four states ----
        r = out["best"]
        summary = out["summary"]
        self.assertIsNotNone(r, msg=summary)
        self.assertLessEqual(r["normalization_max_diff"], 1e-12)
        self.assertLessEqual(r["mixing_max_diff"], 1e-12)
        self.assertTrue(r["feasible"] and r["solver_success"])
        self.assertLessEqual(r["column_defect"], 1e-12)
        valid = [v["final_cost"] for v in out["runs"] if v["feasible"] and v["solver_success"]]
        self.assertEqual(r["average_entropy"], min(valid))

        # independent reconstruction and constraint checks
        phi = _restore_states(r)
        w_test = bbpssw.werner(5.0 / 8.0)
        mix = sum(np.outer(phi[:, i], phi[:, i].conj()) for i in range(4)) / 4.0
        self.assertLessEqual(float(np.max(np.abs(mix - w_test))), 1e-12)
        norm = np.real(np.einsum('ij,ij->j', phi.conj(), phi))
        self.assertLessEqual(float(np.max(np.abs(norm - 1.0))), 1e-12)

        # per-state entanglement independently measured; average in range
        expected_avg = 0.0
        for i in range(4):
            ent = _reduced_entropy_partial_trace(phi[:, i])
            self.assertAlmostEqual(ent, r["per_state_entropy"][i], places=12)
            expected_avg += ent / 4.0
        self.assertAlmostEqual(expected_avg, r["average_entropy"], places=12)
        self.assertLessEqual(abs(expected_avg - bm.ANALYTIC_REF), 1e-9)

        # Each entropy is compared separately with the printed number.
        self.assertFalse(r["claim_matches"])
        self.assertTrue(all(v > 0.0005 for v in r["differences_per_state"]))
        self.assertTrue(r["reference_passed"])
        self.assertLessEqual(abs(r["delta_vs_reference"]), 1e-9)
        self.assertEqual(summary["n_runs"], 16)
        self.assertGreaterEqual(summary["n_feasible"], 1)


if __name__ == "__main__":
    unittest.main()
