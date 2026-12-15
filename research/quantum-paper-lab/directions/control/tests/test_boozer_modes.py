import csv
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import boozer_modes as bm
from sample_boozer_modes import jump


class Modes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = bm.Model(0.17)
        cls.drift, cls.ops = bm.operators(0.17)

    def test_trace_preservation(self):
        self.assertEqual(self.drift.shape, (288, 288))
        self.assertEqual(len(self.ops), 14)
        np.testing.assert_allclose(
            self.drift
            + bm.dagger(self.drift)
            + sum(bm.dagger(j) @ j for j in self.ops),
            0,
            atol=1e-13,
        )
        self.assertEqual([len(g) for g in bm.GROUPS], [18, 50, 82, 78, 46, 14])

    def test_block_gain_against_full_lindblad_gain(self):
        rng = np.random.default_rng(42)

        def assemble(blocks):
            matrix = np.zeros_like(self.drift)
            for g, b in zip(bm.GROUPS, blocks, strict=True):
                matrix[np.ix_(g, g)] = b
            return matrix

        psi = rng.normal(size=288) + 1j * rng.normal(size=288)
        blocks = [np.outer(psi[g], psi[g].conj()) for g in bm.GROUPS]
        rho = assemble(blocks)
        expected = sum(j @ rho @ bm.dagger(j) for j in self.ops)
        np.testing.assert_allclose(assemble(self.m.feed(blocks)), expected, atol=1e-13)

    def test_dark_and_zero_pump(self):
        for f in (3, 4):
            self.assertLess(bm.dark_residual(f), 1e-10)
        drift, ops = bm.operators(0)
        # The y field precesses individual Zeeman states within the vacuum manifold.
        vacuum = np.zeros_like(drift)
        indices = np.arange(0, 63, 9)
        vacuum[indices, indices] = 1 / 7
        np.testing.assert_allclose(
            drift @ vacuum + vacuum @ bm.dagger(drift), 0, atol=1e-14
        )
        for op in ops:
            np.testing.assert_array_equal(op[:, :63:9], 0)

    def test_stationary_and_count_normalization(self):
        s = self.m.steady()
        self.assertLess(max(s["residual"], s["trace_error"], s["hermiticity"]), 1e-8)
        self.assertGreaterEqual(s["min_eig"], -1e-9)
        self.assertAlmostEqual(s["prediction"], (s["na"] + s["nb"]) / 2)
        checks = bm.jumping(bm.REF.with_name("jumps.csv"))
        self.assertAlmostEqual(checks[0]["jumps"], 0.01246034531, places=9)
        self.assertTrue(all(abs(c["z"]) < 5 for c in checks))

    def test_zero_lag(self):
        for x, ref in ((0.17, 0.3), (0.83, 0.6)):
            g = bm.correlation(x, ref)
            self.assertAlmostEqual(g["raw"], g["factorial"], places=10)
            self.assertLess(g["quadrature_change"], 1e-7)
            self.assertLess(g["raw"], g["smoothed"])
            self.assertLess(g["delta"], -0.05)

    def test_jump_normalization(self):
        rng = np.random.default_rng(100)
        k = 1
        v = np.zeros(len(bm.GROUPS[k]), complex)
        v[np.searchsorted(bm.GROUPS[k], 27)] = 1
        for _ in range(24):
            t, k, v, c = jump(self.m, k, v, rng)
            self.assertGreater(t, 0)
            self.assertIn(c, range(14))
            self.assertAlmostEqual(np.linalg.norm(v), 1)

    def test_panel_boundaries_and_mismatch(self):
        with bm.REF.open() as f:
            lines = list(csv.DictReader(f))
        for panel, n in (("12c", 51), ("12d", 48)):
            group = [r for r in lines if r["panel"] == panel]
            self.assertEqual(len(group), n)
            x = [float(r["x"]) for r in group]
            self.assertEqual(x, sorted(set(x)))
            self.assertEqual((x[0], float(group[0]["paper"])), (0, 0))
            y = bm.Model(x[-1]).steady()["prediction"]
            self.assertGreater(y - float(group[-1]["paper"]), bm.TOL)


if __name__ == "__main__":
    unittest.main()
