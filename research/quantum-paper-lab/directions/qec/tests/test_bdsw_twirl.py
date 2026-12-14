"""Tests for bdsw_twirl.py (BDSW quant-ph/9604024v2, Table 4, Eqs. 99-103)."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from bbpssw import SINGLET, PHIM, PHIP, PSIP
import bdsw_twirl as bt


class BDSWTwirlTest(unittest.TestCase):
    def setUp(self):
        self.out = bt.simulate()

    def test_serialisable(self):
        json.dumps(self.out, allow_nan=False)  # must not raise
        self.assertEqual(self.out["basis_order"], ["Psi-", "Phi-", "Phi+", "Psi+"])
        self.assertEqual(self.out["tolerance"], 1e-12)

    def test_common_fields(self):
        for key in ("table4", "eq100", "eq101", "eq102", "eq103"):
            self.assertIn(key, self.out)
            for field in ("matched", "denominator", "max_absolute_error", "rows"):
                self.assertIn(field, self.out[key], key)

    def test_all_matched(self):
        for key in ("table4", "eq100", "eq101", "eq102", "eq103"):
            entry = self.out[key]
            n = 4 if key in ("eq102", "eq103") else 16
            self.assertEqual(len(entry["rows"]), n)
            self.assertEqual(entry["denominator"], n)
            self.assertEqual(entry["matched"], entry["denominator"], key)
            self.assertLessEqual(entry["max_absolute_error"], 1e-12, key)


    def test_short_lists_require_diagonal_inputs(self):
        for key in ("eq102", "eq103"):
            extra = self.out["off_diagonal_diagnostics"][key]
            self.assertEqual((extra["matched"], extra["denominator"]), (0, 12))
            self.assertAlmostEqual(extra["max_absolute_error"], 1 / 3, places=12)


class Table4Test(unittest.TestCase):
    """Table 4 images computed from scratch against (I+i sigma)/sqrt(2)."""

    def image(self, sigma, bell, basis):
        """Bell-basis coordinates of (U x U)|bell> for U=(I+i sigma)/sqrt(2)."""
        u = (bt.I + 1j * sigma) / np.sqrt(2)
        img = np.kron(u, u) @ bell
        return np.array([np.vdot(ket, img) for ket in basis])

    def test_identity(self):
        basis = [SINGLET, PHIM, PHIP, PSIP]
        mat = bt.to_bell_basis(np.eye(4))
        for i, ket in enumerate(basis):
            coords = np.array([np.vdot(b, ket) for b in basis])
            self.assertTrue(np.allclose(coords, np.eye(4)[i], rtol=0, atol=1e-12))
        self.assertTrue(np.allclose(mat, np.eye(4), rtol=0, atol=1e-12))

    def test_bx_phases(self):
        basis = [SINGLET, PHIM, PHIP, PSIP]
        self.assertTrue(np.allclose(
            self.image(bt.X, PHIP, basis), [0, 0, 0, 1j], rtol=0, atol=1e-12))
        self.assertTrue(np.allclose(
            self.image(bt.X, PSIP, basis), [0, 0, 1j, 0], rtol=0, atol=1e-12))

    def test_by_phases(self):
        basis = [SINGLET, PHIM, PHIP, PSIP]
        self.assertTrue(np.allclose(
            self.image(bt.Y, PHIM, basis), [0, 0, 0, -1], rtol=0, atol=1e-12))
        self.assertTrue(np.allclose(
            self.image(bt.Y, PSIP, basis), [0, 1, 0, 0], rtol=0, atol=1e-12))

    def test_bz_phases(self):
        basis = [SINGLET, PHIM, PHIP, PSIP]
        self.assertTrue(np.allclose(
            self.image(bt.Z, PHIM, basis), [0, 0, 1j, 0], rtol=0, atol=1e-12))
        self.assertTrue(np.allclose(
            self.image(bt.Z, PHIP, basis), [0, 1j, 0, 0], rtol=0, atol=1e-12))


class WernerCheckTest(unittest.TestCase):
    def test_werner_form_preserves_singlet(self):
        m = np.arange(1, 17, dtype=complex).reshape(4, 4)
        w = bt.werner_form(m)
        self.assertAlmostEqual(w[0, 0], 1.0)
        self.assertAlmostEqual(w[1, 1], (m[1, 1] + m[2, 2] + m[3, 3]) / 3)
        # off-diagonals and singlet-triplet couplings vanish
        self.assertTrue(np.allclose(w - np.diag(np.diag(w)), 0, atol=1e-15))
        self.assertEqual(w[0, 1], 0)


class GroupWordTest(unittest.TestCase):
    def test_word_products_follow_table4(self):
        # By maps Phi- to -Psi+, then Bx sends -Psi+ to -i Phi+.
        np.testing.assert_allclose(bt.word_matrix("xy")[:, 1], [0, 0, -1j, 0],
                                   rtol=0, atol=1e-12)
        for long, short in zip(bt.E102_WORDS, bt.E103_WORDS):
            np.testing.assert_allclose(bt.word_matrix("x") @ bt.word_matrix(long),
                                       bt.word_matrix(short), rtol=0, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
