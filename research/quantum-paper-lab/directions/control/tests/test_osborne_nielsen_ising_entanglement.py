import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import osborne_nielsen_ising_entanglement as on


class OsborneNielsenIsing(unittest.TestCase):
    def test_critical_single_site_entropy(self):
        s1 = on.single_site_entropy_ground(1.0)
        self.assertAlmostEqual(s1, on.binary_entropy(0.5 + 1.0 / math.pi), places=9)
        self.assertAlmostEqual(on.single_site_entropy_ground(0.0), 0.0, places=8)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = on.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertAlmostEqual(res["nnn_concurrence_peak_lam"], 1.0, delta=0.01)


if __name__ == "__main__":
    unittest.main()
