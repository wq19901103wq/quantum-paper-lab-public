"""Unit checks for scripts/nakajima_multiplexing.py."""
import importlib.util
import unittest
from pathlib import Path

import numpy as np

SPEC = importlib.util.spec_from_file_location(
    "nakajima_multiplexing",
    Path(__file__).resolve().parent.parent / "scripts" / "nakajima_multiplexing.py")
nm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nm)


class TestNakajimaMultiplexing(unittest.TestCase):
    def test_narma2_reference(self):
        # Constant input: y* = 0.4 y* + 0.4 y*^2 + 0.6 s^3 + 0.1.
        s = np.full(5000, 0.1)
        y = nm.narma_targets(s, "NARMA2")
        # 0.4 y^2 - 0.6 y + (0.6 s^3 + 0.1) = 0; the root reached from y=0
        # is the smaller one.
        c = 0.6 * 0.1 ** 3 + 0.1
        steady = (0.6 - np.sqrt(0.36 - 4 * 0.4 * c)) / 0.8
        # y[5000] is the last step fed with the constant input
        self.assertAlmostEqual(y[5000], steady, places=6)

    def test_narma_window_count(self):
        # Fujii-convention recurrence of order n at step k:
        # y[k+1] = .3 y[k] + .05 y[k] * sum(y[k-n+1..k]) + 1.5 s[k-n+1] s[k]
        # + .1
        rng = np.random.default_rng(7)
        s = 0.2 * rng.uniform(0.0, 1.0, 300)
        y = nm.narma_targets(s, "NARMA10")
        k = 250
        window = y[k - 9:k + 1].sum()
        recomputed = 0.3 * y[k] + 0.05 * y[k] * window \
            + 1.5 * s[k - 9] * s[k] + 0.1
        self.assertAlmostEqual(y[k + 1], recomputed, places=12)

    def test_narma2_matches_fujii_convention(self):
        # identical recurrence and alignment as scripts/fujii_narma.py
        rng = np.random.default_rng(21)
        s = 0.2 * rng.uniform(0.0, 1.0, 500)
        y = nm.narma_targets(s, "NARMA2")
        yref = np.zeros(502)
        for k in range(501):
            sk = s[k] if k < len(s) else 0.0
            ykm1 = yref[k - 1] if k >= 1 else 0.0
            yref[k + 1] = 0.4 * yref[k] + 0.4 * yref[k] * ykm1 \
                + 0.6 * sk ** 3 + 0.1
        self.assertTrue(np.allclose(y, yref))

    def test_kraus_blocks_match_full_state(self):
        # Propagating the reduced state with the 16x16 Kraus blocks must
        # reproduce the full 32x32 conjugation of the injected state, and
        # block-diagonal observables must give the same <Z_i> values.
        rng = np.random.default_rng(11)
        matrix, _ = nm.hamiltonian(rng)
        tau = 1.7
        blocks, obs0, obs1 = nm.trial_operators(matrix, tau)
        energies, vectors = np.linalg.eigh(matrix)
        unitary = (vectors * np.exp(-1j * tau * energies)) @ vectors.conj().T
        inputs = np.random.default_rng(12).uniform(0.0, 1.0, 8)
        rest = np.zeros((nm.REST_DIM, nm.REST_DIM), complex)
        rest[0, 0] = 1.0
        rho = np.zeros((nm.DIM, nm.DIM), complex)
        rho[0, 0] = 1.0
        for u in inputs:
            rest_full = np.einsum(
                "arac->rc", rho.reshape(2, nm.REST_DIM, 2, nm.REST_DIM))
            injected = np.zeros((nm.DIM, nm.DIM), complex)
            injected[:nm.REST_DIM, :nm.REST_DIM] = (1 - u) * rest_full
            injected[nm.REST_DIM:, nm.REST_DIM:] = u * rest_full
            # expectation values from the current (pre-update) state
            a = (1 - u) * obs0 + u * obs1
            val_reduced = np.einsum("qvab,ba->qv", a, rest).real
            # reduced-state Kraus propagation
            b00, b01 = blocks[0, 0], blocks[0, 1]
            b10, b11 = blocks[1, 0], blocks[1, 1]
            rest = ((1 - u) * (b00 @ rest @ b00.conj().T
                               + b10 @ rest @ b10.conj().T)
                    + u * (b01 @ rest @ b01.conj().T
                           + b11 @ rest @ b11.conj().T))
            # full-state propagation
            rho = unitary @ injected @ unitary.conj().T
            rest_ref = np.einsum(
                "arac->rc", rho.reshape(2, nm.REST_DIM, 2, nm.REST_DIM))
            self.assertTrue(np.allclose(rest, rest_ref, atol=1e-10))
            full_op = np.zeros((nm.N_QUBITS, nm.V_MAX, nm.DIM, nm.DIM),
                               complex)
            full_op[:, :, :nm.REST_DIM, :nm.REST_DIM] = obs0
            full_op[:, :, nm.REST_DIM:, nm.REST_DIM:] = obs1
            val_full = np.einsum("qvij,ji->qv", full_op, injected).real
            self.assertTrue(np.allclose(val_reduced, val_full, atol=1e-10))

    def test_injected_qubit_readout(self):
        # Right after injecting u into |0...0>, <Z_1> = 1 - 2u.
        rng = np.random.default_rng(13)
        matrix, _ = nm.hamiltonian(rng)
        inputs = np.zeros(nm.WASHOUT + 2) + 0.37
        feats, err = nm.reservoir_features(matrix, inputs, tau=0.001)
        self.assertLess(err, 1e-9)
        self.assertAlmostEqual(feats[0, 0, 0], 1.0 - 2.0 * 0.37, places=3)
        self.assertAlmostEqual(feats[0, 0, -1], 1.0 - 2.0 * 0.37, places=3)

    def test_reservoir_memory(self):
        # A single 5-qubit reservoir at order 1, V=1 must roughly reconstruct
        # the d=0 input (linear readout of the injected qubit endpoint).
        rng = np.random.default_rng(5)
        matrix, _ = nm.hamiltonian(rng)
        inputs = np.random.default_rng(6).uniform(0.0, 1.0,
                                                  nm.WASHOUT + 100)
        feats, err = nm.reservoir_features(matrix, inputs, tau=1.0)
        self.assertLess(err, 1e-9)
        self.assertEqual(feats.shape, (100, nm.N_QUBITS, nm.V_MAX))
        # d=0 target from the same run.
        idx = np.arange(100) + nm.WASHOUT
        design = np.concatenate(
            [np.ones((100, 1)), feats.reshape(100, -1)], axis=1)
        x = design[:, : 1 + nm.N_QUBITS * 1]  # V=1 subset: first virtual node
        # V=1 uses the v=25 sample (last), so pick column 24 per qubit.
        x = np.concatenate(
            [np.ones((100, 1)), feats[:, :, 24]], axis=1)
        w, _, _, _ = np.linalg.lstsq(x[:-50], (inputs[idx])[:-50], rcond=1e-15)
        pred = x[-50:] @ w
        mf = nm.memory_functions(pred[:, None], inputs[idx][-50:, None])
        self.assertGreater(mf[0], 0.9)

    def test_trace_preservation(self):
        rng = np.random.default_rng(9)
        matrix, _ = nm.hamiltonian(rng)
        inputs = np.random.default_rng(10).uniform(0.0, 1.0,
                                                   nm.WASHOUT + 50)
        _, err = nm.reservoir_features(matrix, inputs, tau=2.0)
        self.assertLess(err, 1e-9)


if __name__ == "__main__":
    unittest.main()
