import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
import wootters_optimal as wo


class OptimalEnsemble(unittest.TestCase):
    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            metrics = wo.run(Path(tmp) / "metrics.json")
            self.assertEqual((metrics["states"], metrics["random_decompositions"]), (18, 360))
            self.assertTrue(metrics["paper_reproduced"])
            self.assertLess(metrics["max_bfgs_gap"], 1e-9)
            self.assertLess(metrics["max_old_vs_stable"], 1e-9)

    def test_degenerate_and_zero_branches(self):
        for name, rho, expected in wo.controls():
            with self.subTest(name=name):
                row, z = wo.evaluate(name, rho, expected)
                self.assertLess(row["control_error"], 1e-12)
                np.testing.assert_allclose(z @ z.conj().T, rho, atol=1e-12, rtol=0)
                np.testing.assert_allclose(wo.measure(z)[2], expected, atol=1e-12, rtol=0)
                if name == "rank3":
                    self.assertEqual(z.shape, (4, 4))

    def test_null_direction_and_complex_tilde_basis(self):
        # Bell state with relative phase i plus |00>: rank two but the spin-flip overlap has rank one.
        psi = np.array([0, 1, 1j, 0]) / np.sqrt(2)
        rho = .6*np.outer(psi, psi.conj()) + .4*np.diag([1,0,0,0])
        v, c = wo.spectrum(rho)
        x, lam = wo.tilde_basis(v)
        self.assertAlmostEqual(c, .6, places=12)
        np.testing.assert_allclose(x.conj().T @ wo.SPIN_FLIP @ x.conj(), np.diag(lam), atol=1e-12)
        np.testing.assert_allclose(wo.measure(wo.optimal_decomposition(v))[2], .6, atol=1e-12)

    def test_same_density_does_not_imply_optimality(self):
        bell = np.array([[1,0,0,1], [1,0,0,-1], [0,1,1,0], [0,1,-1,0]]) .T / np.sqrt(8)
        np.testing.assert_allclose(bell @ bell.T, np.eye(4)/4, atol=1e-12)
        self.assertAlmostEqual(wo.measure(bell)[0], 1.)
        self.assertAlmostEqual(wo.measure(wo.optimal_decomposition(bell))[0], 0.)

    def test_archived_components_against_independent_schmidt_entropy(self):
        path = HERE / "results/wootters-optimal-20261226/ensembles.json"
        for case in json.loads(path.read_text()).values():
            rho, z = (np.asarray(case[k]) @ [1, 1j] for k in ("rho", "columns"))
            self.assertLess(np.linalg.norm(z @ z.conj().T - rho), 1e-12)
            target = wo.E_of_C(wo.spectrum(rho)[1])
            for col in z.T:
                w = np.linalg.svd(col.reshape(2, 2), compute_uv=False)**2
                p = w[w > 0] / w.sum()
                self.assertLess(abs(-p @ np.log2(p) - target), 1e-9)
