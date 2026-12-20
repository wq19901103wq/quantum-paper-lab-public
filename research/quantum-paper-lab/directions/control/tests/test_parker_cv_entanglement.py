import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import parker_cv_entanglement as pk


class ParkerCVEntanglement(unittest.TestCase):
    def test_gaussian_closed_form_vs_kernel(self):
        e_ana = pk.gaussian_entanglement_exact(0.5, 0.5)
        e_num, tr_num, tr_ana = pk.gaussian_kernel_entanglement(0.5, 0.5)
        self.assertAlmostEqual(e_ana, e_num, delta=2e-3)
        self.assertAlmostEqual(tr_num, tr_ana, delta=1e-3)
        p_swap, p0 = pk.swap_P_gaussian(0.5, 0.3)
        self.assertGreaterEqual(p_swap, p0)

    def test_cat_max_and_purification(self):
        e_half = pk.cat_entanglement(math.sqrt(0.5), 2.0)
        e_asym = pk.cat_entanglement(math.sqrt(0.1), 2.0)
        self.assertGreater(e_half, e_asym)
        self.assertGreater(pk.swapped_cat_entanglement_a0b0(math.sqrt(0.3), 2.0), pk.cat_entanglement(math.sqrt(0.3), 2.0))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = pk.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
