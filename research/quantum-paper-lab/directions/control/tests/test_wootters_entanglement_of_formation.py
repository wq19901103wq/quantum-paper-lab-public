import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import wootters_entanglement_of_formation as wo


class WoottersEOF(unittest.TestCase):
    def test_bell_and_product(self):
        bell = wo.np.array([0, 1, -1, 0], dtype=complex) / math.sqrt(2)
        self.assertAlmostEqual(wo.concurrence(wo.np.outer(bell, bell.conj())), 1.0, places=12)
        self.assertAlmostEqual(wo.E_of_C(1.0), 1.0, places=12)
        self.assertAlmostEqual(wo.E_of_C(0.0), 0.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = wo.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertLess(res["max_numerical_optimization_gap"], 1e-5)


if __name__ == "__main__":
    unittest.main()
