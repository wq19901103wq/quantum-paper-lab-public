"""Unit checks for scripts/nbp_toric.py."""
import importlib.util
import math
import unittest
from pathlib import Path

import numpy as np
import torch

SPEC = importlib.util.spec_from_file_location(
    "nbp_toric", Path(__file__).resolve().parent.parent / "scripts" /
    "nbp_toric.py")
nb = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(nb)


class TestNBPToric(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph_x, cls.graph_z = nb.toric_graphs(4)

    def test_tanner_graph(self):
        g = self.graph_x
        self.assertEqual(g["n_vars"], 2 * 16)
        self.assertEqual(g["n_checks"], 16)
        self.assertEqual(g["n_edges"], 64)
        # every check has exactly 4 edges; every variable borders 2 checks
        self.assertTrue((np.bincount(g["edge_check"]) == 4).all())
        self.assertTrue((np.bincount(g["edge_var"]) == 2).all())
        # stabilizer span has rank L^2 - 1 on each side
        self.assertEqual(len(nb._gf2_rref(g["h_stab"])[1]), 15)

    def test_css_commutation(self):
        # plaquettes commute with stars: H_Z H_X^T = 0 mod 2
        prod = (self.graph_x["h_check"] @ self.graph_x["h_stab"].T) % 2
        self.assertEqual(prod.sum(), 0)

    def test_stabilizer_membership(self):
        g = self.graph_x
        # ker([H_check; logicals]) must equal span(H_stab) exactly:
        # every star passes both tests...
        for row in g["h_stab"][::5]:
            self.assertEqual(((row @ g["h_check"].T) % 2).sum(), 0)
            self.assertEqual(((row @ g["logicals"].T) % 2).sum(), 0)
        # ...and the two logical reps are independent of the check rows
        rank = len(nb._gf2_rref(g["c_mat"])[1])
        self.assertEqual(rank, 17)
        # the reps commute with the stabilizers (valid logical operators)
        self.assertEqual(((g["logicals"] @ g["h_stab"].T) % 2).sum(), 0)
        # a logical rep must NOT be in the stabilizer span
        for row in g["logicals"]:
            self.assertFalse(nb._gf2_in_span(g["h_check"], row))

    def test_trained_bias_translation(self):
        # At L=8, a flattened check index modulo four would depend only on x.
        rng = np.random.default_rng(12)
        for graph in nb.toric_graphs(8):
            model = nb.NBP(graph, cycles=3)
            prior = torch.full((1, 128), 2.0)
            synd = torch.tensor(rng.integers(0, 2, (1, 64)), dtype=torch.float32)
            with torch.no_grad():
                model.b_cv[:] = torch.tensor([-.2, -.4, -.6, -.8])
                base = model(prior, synd).reshape(3, 2, 8, 8)
                for axis in (-1, -2):
                    shifted = synd.reshape(8, 8).roll(2, axis).reshape(1, 64)
                    out = model(prior, shifted).reshape_as(base)
                    torch.testing.assert_close(out, base.roll(2, axis))

    def test_nbp_matches_bp_at_initialization(self):
        g = self.graph_x
        torch.manual_seed(0)
        model = nb.NBP(g, cycles=5)
        rng = np.random.default_rng(7)
        errs = nb.sample_errors(rng, 8, 0.03, g["n_vars"])
        synd = (errs @ g["h_check"].T) % 2
        prior = math.log(1 / 0.03 - 1) * np.ones((8, g["n_vars"]))
        with torch.no_grad():
            posts = model(
                torch.tensor(prior, dtype=torch.float32),
                torch.tensor(synd, dtype=torch.float32))[:, -1].numpy()
        stats = nb.decode_stats(g, posts, errs)
        bp_posts = nb.bp_decode(g, prior, synd, cycles=5)
        stats_bp = nb.decode_stats(g, bp_posts, errs)
        for k in ("flagged", "unflagged", "degenerate"):
            self.assertEqual(stats[k], stats_bp[k],
                             f"{k}: nbp {stats[k]} vs bp {stats_bp[k]}")

    def test_decode_stats_taxonomy(self):
        g = self.graph_x
        errs = np.zeros((3, g["n_vars"]), dtype=np.int64)
        posts = np.full((3, g["n_vars"]), 1e-6)  # sigma ~ 0: decode as identity
        # case 2: single edge error -> residual syndrome -> flagged
        errs[1, 3] = 1
        # case 3: a syndrome-free error with odd logical overlap, decoded as
        # identity -> unflagged; find one by linear algebra
        logical_err = None
        for v in nb._gf2_ker_basis(g["h_check"]):
            if ((v @ g["logicals"].T) % 2).sum() > 0 and \
                    not nb._gf2_in_span(g["h_stab"], v):
                logical_err = v
                break
        self.assertIsNotNone(logical_err)
        errs[2] = logical_err
        stats = nb.decode_stats(g, posts, errs)
        self.assertEqual(stats["n"], 3)
        self.assertEqual(stats["flagged"], 1)
        self.assertEqual(stats["unflagged"], 1)
        self.assertEqual(stats["degenerate"], 0)


if __name__ == "__main__":
    unittest.main()
