import csv
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lewenstein_boundaries as lw


class Boundaries(unittest.TestCase):
    def test_figures(self):
        with (lw.BASE / "reference.csv").open() as f:
            points = list(csv.DictReader(f))
        self.assertEqual(len(points), 50)
        for b, point in zip(lw.GRID, points):
            self.assertEqual(float(point["b"]), b)
            trial = lw.compare(b)
            for key in ("fig1_ew", "fig1_map", "fig2_ew", "fig2_map"):
                self.assertLess(
                    abs(trial[key] - float(point[key])) * lw.HEIGHT / lw.SPANS[int(key[3]) - 1], 0.15
                )
                self.assertLess(abs(float(point[key + "_x"]) - b), 0.0003)

    def test_product_contact_at_infinity(self):
        for b in (0.25, 0.8):
            w, _, z, _ = lw.optimize(b)
            self.assertEqual(z.shape, (8, 8))
            self.assertEqual(np.sum(np.linalg.norm(z[:, :4], axis=1) < 1e-9), 1)
            self.assertTrue(np.all(np.linalg.svd(z.reshape(-1, 2, 4), compute_uv=False)[:, 1] < 1e-12))
            mixed = z.T @ z.conj() / 8
            self.assertGreater(np.linalg.eigvalsh(mixed)[0], 1e-5)
            self.assertLess(abs(np.trace(mixed @ w)), 1e-12)
            with self.assertRaises(ArithmeticError):
                lw.check_products(w - 1e-6 * lw.ID8)

    def test_complex_product_phase(self):
        w = lw.optimize(0.27)[0]
        for r in (0.6, 1.0, 1.5):

            def poly(phi):
                e = np.array([1, r * np.exp(1j * phi)])
                m = np.einsum("a,aicj,c->ij", e.conj(), w.reshape(2, 4, 2, 4), e)
                return np.poly(np.linalg.eigvalsh(m))

            for phi in (0.23, 1.0, 2.1):
                p = (1 + np.cos(3 * phi)) / 2
                np.testing.assert_allclose(
                    poly(phi), p * poly(0) + (1 - p) * poly(np.pi), atol=1e-12, rtol=0
                )

    def test_map_contains_more(self):
        w = lw.optimize(0.01)[0]
        ew, pm = lw.scores(w, 0.7)
        self.assertGreater(ew, 0.00067)
        self.assertLess(pm, -0.00016)
        # The basis of the vector in (22) must track that of the two output systems.
        row = lw.compare(0.5)
        self.assertGreater(row["unrotated_error"], 0.10)
        self.assertLess(row["map_identity_error"], 1e-12)

    def test_noise_root_and_detection_interval(self):
        for b in (0.01, 0.27, 0.99):
            w = lw.optimize(b)[0]
            limits = lw.limits(w, b)
            rho = lw.horodecki_rho_b(b)
            for sign in (-1, 1):
                y = rho + (limits["fig2_map"] + sign * 1e-7) * lw.ID8
                self.assertGreater(sign * np.linalg.eigvalsh(lw.extension(w, y))[0], 0.0)
            for t in np.linspace(0.001, 1, 101):
                ew, pm = lw.scores(w, t)
                self.assertEqual(ew < 0, t < limits["fig1_ew"])
                self.assertEqual(pm < 0, t < limits["fig1_map"])

    def test_old_local_bell_example(self):
        # Local example only. Subtract I/4 from (Bell witness + 0.2 I/4)/1.2.
        bell = np.array([1.0, 0, 0, 1]) / np.sqrt(2)
        pair = np.outer(bell, bell)
        witness = np.eye(4) / 2 - pair
        p = np.eye(4) / 4
        start = (witness + 0.2 * p) / 1.2
        contact = np.array([1.0, 0, 0, 0])
        bound = (contact @ start @ contact) / (contact @ p @ contact)
        end = (start - bound * p) / (1 - bound)
        np.testing.assert_allclose(end, witness, atol=1e-14)
        self.assertGreater(np.linalg.norm(end), np.linalg.norm(start))
        state = 0.38 * pair + 0.62 * p
        self.assertGreater(np.trace(state @ start), 0)
        self.assertLess(np.trace(state @ end), 0)
        rng = np.random.default_rng(20261226)

        def states(d):
            s = rng.normal(size=(5000, d)) + 1j * rng.normal(size=(5000, d))
            return s / np.linalg.norm(s, axis=1, keepdims=True)

        for operator, d in ((end, 2), (lw.optimize(0.5)[0], 4)):
            vectors = (states(2)[:, :, None] * states(d)[:, None, :]).reshape(5000, -1)
            self.assertGreater(
                np.einsum("ni,ij,nj->n", vectors.conj(), operator, vectors).real.min(), -1e-8
            )
