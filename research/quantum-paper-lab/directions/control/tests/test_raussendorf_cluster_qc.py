import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import raussendorf_cluster_qc as rc


class RaussendorfClusterQC(unittest.TestCase):
    def test_cluster_stabilizers(self):
        edges = [(0, 1), (1, 2), (2, 3)]
        self.assertLess(rc.check_stabilizers(rc.phase_gate_S(4, edges), 4, edges), 1e-12)

    def test_identity_and_hadamard(self):
        psi = rc.np.array([0.6, 0.8j])
        self.assertGreater(rc.run_rotation_5q(psi, 0.0, 0.0, 0.0, [0, 0, 0, 0]), 1.0 - 1e-9)
        self.assertGreater(rc.run_hadamard_5q(psi, [1, 0, 1, 0]), 1.0 - 1e-9)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = rc.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
