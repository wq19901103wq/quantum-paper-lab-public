import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vedral_plenio_relative_entropy as vp


class VedralPlenioRelativeEntropy(unittest.TestCase):
    def test_werner_and_bures(self):
        self.assertAlmostEqual(vp.werner_er(0.75), math.log(2) + 0.75 * math.log(0.75) + 0.25 * math.log(0.25), places=14)
        self.assertEqual(vp.werner_er(0.4), 0.0)
        self.assertGreater(vp.wootters_eof(0.75), vp.werner_er(0.75) / math.log(2))

    def test_fig2_bell_fidelity(self):
        singlet = np.array([0, 1, -1, 0]) / math.sqrt(2)
        projector = np.outer(singlet, singlet)
        spin_flip = np.kron([[0, -1j], [1j, 0]], [[0, -1j], [1j, 0]])
        for fidelity in (0.4, 0.5, 0.75, 1.0):
            state = fidelity * projector + (1 - fidelity) * (np.eye(4) - projector) / 3
            np.testing.assert_allclose(singlet @ state @ singlet, fidelity, atol=1e-15)
            flipped = spin_flip @ state.conj() @ spin_flip
            roots = np.sqrt(np.maximum(np.linalg.eigvals(state @ flipped).real, 0))
            concurrence = max(0.0, 2 * roots.max() - roots.sum())
            if fidelity == 1:
                expected = 1.0
            else:
                x = (1 + math.sqrt(1 - concurrence ** 2)) / 2
                expected = -x * math.log2(x) - ((1 - x) * math.log2(1 - x) if x < 1 else 0)
            self.assertAlmostEqual(vp.wootters_eof(fidelity), expected, places=12)
        self.assertEqual(vp.wootters_eof(0.5), 0.0)

    def test_relative_entropy_support(self):
        ket = np.array([1, 1j]) / math.sqrt(2)
        state = np.outer(ket, ket.conj())
        self.assertAlmostEqual(vp.rel_entropy(state, state), 0.0, places=14)
        self.assertTrue(math.isinf(vp.rel_entropy(state, np.eye(2) - state)))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = vp.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertTrue(res["local_checks"]["fig2_strict_gap"])
            ex1 = res["examples"]["ex1_lam=0.6"]
            self.assertLess(ex1["diff"], 1e-5)
            self.assertLess(res["separable_er_nats"], 1e-6)


if __name__ == "__main__":
    unittest.main()
