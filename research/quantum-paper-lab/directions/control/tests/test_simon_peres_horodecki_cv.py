import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import simon_peres_horodecki_cv as sp


class SimonPeresHorodeckiCV(unittest.TestCase):
    def test_tmsv_criterion(self):
        r = 0.5
        n = 0.5 * math.cosh(2 * r)
        c = -0.5 * math.sinh(2 * r)
        V = sp.np.array([[n, 0, c, 0], [0, n, 0, -c], [c, 0, n, 0], [0, -c, 0, n]])
        self.assertTrue(sp.simon_entangled(V))
        self.assertLess(sp.pt_min_eig(V), 0.5)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = sp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(res["simon_vs_ppt_agreement_500"])


if __name__ == "__main__":
    unittest.main()
