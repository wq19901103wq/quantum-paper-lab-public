import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dennis_topological_memory as dm


class DennisTopologicalMemory(unittest.TestCase):
    def test_toric_code_checks_commute(self):
        _, stars, plaqs = dm.toric_code_data(3)
        for s in stars:
            for p in plaqs:
                self.assertEqual(bin(s & p).count("1") % 2, 0)

    def test_hashing_bound(self):
        self.assertAlmostEqual(dm.binary_entropy(0.1100278644), 0.5, places=8)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dm.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
