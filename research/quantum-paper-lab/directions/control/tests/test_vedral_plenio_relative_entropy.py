import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import vedral_plenio_relative_entropy as vp


class VedralPlenioRelativeEntropy(unittest.TestCase):
    def test_werner_and_bures(self):
        self.assertAlmostEqual(vp.werner_er(0.75), math.log(2) + 0.75 * math.log(0.75) + 0.25 * math.log(0.25), places=14)
        self.assertEqual(vp.werner_er(0.4), 0.0)
        self.assertGreater(vp.wootters_eof(0.75), vp.werner_er(0.75) / math.log(2))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = vp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["max_example_diff_nats"], 1e-5)
            self.assertLess(res["separable_er_nats"], 1e-6)


if __name__ == "__main__":
    unittest.main()
