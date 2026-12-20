from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import murao_multiparticle_purification as mm


class MuraoMultiparticlePurification(unittest.TestCase):
    def test_indirect_thresholds(self):
        self.assertAlmostEqual(mm.indirect_threshold(3), 5.0 / 12.0, places=14)
        self.assertAlmostEqual(mm.indirect_threshold(4), 3.0 / 8.0, places=14)
        self.assertAlmostEqual(mm.indirect_threshold(5), 17.0 / 48.0, places=14)
        self.assertAlmostEqual(mm.indirect_threshold(6), 11.0 / 32.0, places=14)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = mm.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["pairing_recurrence_max_diff"], 1e-12)
            self.assertAlmostEqual(res["table1"][0]["computed_A"], 0.539458, places=5)


if __name__ == "__main__":
    unittest.main()
