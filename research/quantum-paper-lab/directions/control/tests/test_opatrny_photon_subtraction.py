import math
import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import opatrny_photon_subtraction as op


class OpatrnyPhotonSubtraction(unittest.TestCase):
    def test_resource_normalization_and_entropy(self):
        _, c0, p0 = op.resource_coeffs(0.8178, 0, 0, 0.0, 0.0)
        self.assertAlmostEqual(p0, 1.0, places=5)
        self.assertGreater(op.entropy_bits(c0), 2.7)
        _, c1, p1 = op.resource_coeffs(0.8178, 1, 1, 0.15, 0.15)
        self.assertAlmostEqual(p1, 0.0039, delta=1e-4)
        self.assertGreater(op.entropy_bits(c1), op.entropy_bits(c0) + 1.0)

    def test_cat_amplitudes_and_displacement(self):
        a = op.cat_amplitudes(1.5j)
        self.assertAlmostEqual(float(np.sum(abs(a) ** 2)), 1.0, places=12)
        D = op.displacement_matrix(0.3 + 0.4j, 14)
        sub_gram = (D.conj().T @ D)[:6, :6]
        self.assertAlmostEqual(float(np.max(abs(sub_gram - np.eye(6)))), 0.0, delta=1e-8)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = op.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
