import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_giedke_inseparability as dg


class DuanGiedkeInseparability(unittest.TestCase):
    def test_tmsv_variance_and_ppt_agreement(self):
        for r in (0.1, 0.5, 1.0, 1.5):
            n = math.cosh(2 * r)
            c = -math.sinh(2 * r)
            self.assertAlmostEqual(dg.dgcz_variance(n, c, -c, 1.0), 2.0 * math.exp(-2 * r), places=12)
            self.assertEqual(dg.dgcz_variance(n, c, -c, 1.0) < 2.0,
                             dg.simon_symplectic_eigenvalue(n, c, -c) < 0.5)

    def test_thermal_loss_critical_time(self):
        r, eta, nb = 1.0, 0.05, 0.1
        tc = dg.thermal_loss_crit_time(r, eta, nb)
        # Just before t_crit the state is entangled; just after it is separable
        for t, ent in ((tc * 0.999, True), (tc * 1.001, False)):
            t2 = math.exp(-2 * eta * t)
            n = math.cosh(2 * r) * t2 + (2 * nb + 1) * (1 - t2)
            c = -math.sinh(2 * r) * t2
            self.assertEqual(dg.dgcz_variance(n, c, -c, 1.0) < dg.dgcz_bound(1.0), ent)
        self.assertAlmostEqual(dg.dgcz_bound(2.0), 4.25, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = dg.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(res["dgcz_vs_ppt_agreement"])
            self.assertTrue(any(abs(x["a"] - 1) > 0.01 for x in res["asymmetric_loss"]))
            self.assertTrue(res["separable_states_satisfy_bound"])
            self.assertEqual(res["separable_count"], 300)
            self.assertGreaterEqual(res["separable_min_margin"], -1e-12)
            self.assertLess(res["critical_pt_max_error"], 1e-9)
            self.assertGreater(res["higher_nbar_ratio"], res["large_nbar_asymptotic_ratio"])


if __name__ == "__main__":
    unittest.main()
