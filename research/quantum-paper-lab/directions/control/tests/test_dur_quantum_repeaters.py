import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dur_quantum_repeaters as dq


class DurQuantumRepeaters(unittest.TestCase):
    def test_fixed_points_and_swapping(self):
        fmin, fmax = dq.dur_fixed_points(0.97, 1.0)
        self.assertAlmostEqual(fmin + fmax, 1.5, places=12)
        self.assertAlmostEqual(dq.swapping_fidelity(1.0, 5), 1.0, places=14)
        self.assertAlmostEqual(dq.swapping_fidelity(0.75, 2), 7.0 / 12.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dq.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["scheme_A_eq9_vs_exact_max_diff"], 1e-12)
            self.assertAlmostEqual(res["purification_gate_threshold_p2"], math.sqrt(0.9), places=12)


if __name__ == "__main__":
    unittest.main()
