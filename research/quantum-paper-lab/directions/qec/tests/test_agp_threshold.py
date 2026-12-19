import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import agp_threshold as agp


class AGPThreshold(unittest.TestCase):
    def test_circuit_counts(self):
        from collections import Counter
        self.assertEqual(len(agp.OPS), 575)
        c = Counter(o[0] for o in agp.OPS)
        self.assertEqual(c[1] + c[2], 88)
        self.assertEqual(c[3] + c[4], 112)
        self.assertEqual(c[5] + c[6], 112)
        self.assertEqual(c[7], 263)
        self.assertEqual(len(agp.OPS) - c[1] - c[2], 487)

    def test_threshold_formula(self):
        apr, app, eps0 = agp.threshold(35235, math.comb(575, 3), 50, 8)
        self.assertAlmostEqual(apr, 36107.93, places=1)
        self.assertAlmostEqual(app, 36510.44, places=1)
        self.assertAlmostEqual(eps0, 2.739e-5, delta=1e-9)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"metrics.json"
            r = agp.run(out)
            self.assertTrue(r["adversarial_exact_match"])
            self.assertFalse(r["paper_reproduced"])
            self.assertEqual(r["A_adversarial"], 35235)
            self.assertEqual(r["A_no_storage"], 22701)


if __name__ == "__main__":
    unittest.main()
