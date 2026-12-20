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
            self.assertFalse(res["paper_reproduced"])
            self.assertTrue(res["checks"]["table_b"])
            self.assertFalse(res["checks"]["table_a"])
            self.assertLess(res["fig2_max_abs_error"]["direct"], 0.01)
            self.assertGreater(res["fig2_max_abs_error"]["indirect"], 0.01)
            self.assertAlmostEqual(mm.efficiency(0.94073, False), 0.43349, delta=0.001)
            self.assertEqual(mm.efficiency(0.95, False, max_steps=1), 0)
            self.assertEqual(mm.efficiency(0.4, True), 0)
            self.assertLess(res["pairing_recurrence_max_diff"], 1e-12)
            self.assertAlmostEqual(res["table1"][0]["computed_A"], 0.539458, places=5)


if __name__ == "__main__":
    unittest.main()
