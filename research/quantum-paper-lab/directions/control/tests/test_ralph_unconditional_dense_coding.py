import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ralph_unconditional_dense_coding as rc


class RalphUnconditionalDenseCoding(unittest.TestCase):
    def test_capacities_and_crossovers(self):
        self.assertAlmostEqual(rc.c_squeezed_homodyne(1.0), math.log2(3.0), places=14)
        self.assertAlmostEqual(rc.c_dense(rc.v_opt_dense(3.0), 3.0), rc.c_dense_opt(3.0), places=12)
        self.assertAlmostEqual(rc.c_coherent_homodyne(0.477967243), rc.c_dense_opt(0.477967243), places=6)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = rc.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertAlmostEqual(res["nbar5_thresholds"]["V_max_s"], 0.4864456563, places=8)
            self.assertAlmostEqual(res["asymptotes"]["V_max_F_exact"], 1.0 / math.e, places=12)


if __name__ == "__main__":
    unittest.main()
