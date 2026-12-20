import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import macchiavello_qpa_convergence as mq


class MacchiavelloQPAConvergence(unittest.TestCase):
    def test_qpa_map_and_g(self):
        out, p = mq.qpa_map([0.5, 0.3, 0.1, 0.1])
        self.assertAlmostEqual(p, 0.68, places=14)
        self.assertAlmostEqual(out[0], (0.25 + 0.09) / 0.68, places=14)
        self.assertLess(mq.g_func(0.1, 0.1), 0.0)
        self.assertAlmostEqual(mq.f_lyapunov(0.8, 0.1), 0.48, places=14)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = mq.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertLess(res["qpa_map_vs_exact_max_diff"], 1e-13)
            self.assertAlmostEqual(res["cubic_root_y0"], 0.2051227438, places=8)


if __name__ == "__main__":
    unittest.main()
