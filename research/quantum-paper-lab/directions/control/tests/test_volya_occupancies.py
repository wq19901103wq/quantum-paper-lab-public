import sys
from pathlib import Path
import json
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import volya_occupancies as v


class VolyaOccupancies(unittest.TestCase):
    def test_interaction(self):
        h = v.interaction(v.SEED)
        np.testing.assert_allclose(h, h.T, rtol=0, atol=1e-12)
        self.assertEqual(sum(v.OCC), 35)
        self.assertEqual(np.var(v.ENERGY), 12)
        self.assertEqual(h[0, -1], 0)
        # Diagonal includes six pairs. Exchanging the two highest levels
        # changes one orbital and sums over three spectators.
        w = np.zeros((28, 28))
        w[np.triu_indices(28)] = np.random.default_rng(v.SEED).normal(size=406)
        self.assertAlmostEqual(h[0, 0], sum(w[i, i] for i, p in enumerate(v.PAIRS) if p[1] < 4))
        self.assertAlmostEqual(
            h[0, 1], sum(w[v.PAIRS.index((i, 3)), v.PAIRS.index((i, 4))] for i in range(3))
        )
        self.assertAlmostEqual(
            h[0, v.CONFIGS.index((0, 2, 4, 5))], -w[v.PAIRS.index((1, 3)), v.PAIRS.index((4, 5))]
        )

    def test_spectrum(self):
        h = v.interaction(v.SEED) + np.diag(v.ENERGY)
        for g in [0, 20, 50, 100, 399.6]:
            e, u, n = v.spectrum(h, g)
            w = -2 * e.imag
            self.assertLess(abs(sum(w) - 35 * g), 1e-9)
            self.assertLess(abs(sum(n) - 35), 1e-9)
            if g:
                self.assertLess(v.derivative_check(h, g, e, n), 1e-5)
                np.testing.assert_allclose(w / g, (abs(u[v.OCC]) ** 2).sum(axis=0), atol=1e-11, rtol=0)
        self.assertEqual((sum(w < 0.2 * g), sum(w > 0.8 * g)), (35, 35))

    def test_literal(self):
        self.assertAlmostEqual(v.fraction(np.array([-1.0, 1.0, 0.0])), 100)
        self.assertAlmostEqual(v.fraction(np.array([-1.0, 1.0, 0.0]), False), 200 / 3)
        self.assertLess(v.spin()["max_error"], 1e-9)
        self.assertEqual(v.spin()["rank_at_ep"], 1)

    def test_coordinates(self):
        r = json.loads((v.BASE / "reference.json").read_text())
        self.assertEqual(len(r["fig6"]), 14)
        self.assertEqual(sum(s["points"] for s in r["fig6"]), 30901)
        self.assertLess(r["fig5"]["step_error"], 0.04)
        self.assertEqual(len(r["fig5"]["last_width"]), 70)
        self.assertEqual([len(x) for x in r["fig7"].values()], [200] * 3)
        self.assertAlmostEqual(r["fig7"]["50"][0], 9.72927, places=4)

    def test_tracks_use_last_frame(self):
        # At unit scale both cutoffs accidentally give 35+35. At 12x the
        # wrong denominator (peak gamma 119.2) gives 9 slow and 36 fast.
        h = 12 * v.interaction(v.SEED) + np.diag(v.ENERGY)
        result, _ = v.track(h)
        last = -2 * v.eigvals(v.matrix(h, 399.6)).imag
        self.assertAlmostEqual(result["final_gamma"], 399.6)
        np.testing.assert_allclose(result["last_width"], np.sort(last), atol=1e-8, rtol=0)
        self.assertEqual(result["slow"], sum(last < 0.2 * 399.6))
        self.assertEqual(result["fast"], sum(last > 0.8 * 399.6))
        self.assertEqual((result["slow"], result["fast"]), (33, 34))
        self.assertNotEqual(result["slow"], sum(last < 0.2 * result["peak_gamma"]))
