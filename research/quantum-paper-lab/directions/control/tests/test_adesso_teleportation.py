import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adesso_teleportation as a


class Teleportation(unittest.TestCase):
    def test_splitter_normalization(self):
        for n in a.old.NS:
            u = a.splitter(n)
            np.testing.assert_allclose(u @ u.T, np.eye(n), atol=1e-13)
            np.testing.assert_allclose(u[:, 0], 1/math.sqrt(n))
            x, p = a.covariance(n, 0., 0.)
            vx, vp = a.noise(x, p, 0.)
            self.assertAlmostEqual(a.fidelity(vx, vp), .5, places=13)
            self.assertAlmostEqual(a.old.p_tot_variance(n, 0., 0., 0.), n/2)
            self.assertAlmostEqual(vp, 2.)

    def test_three_separate_resources(self):
        ref = a.inset_case(5)
        self.assertGreater(ref["optimal"], ref["unbiased"])
        self.assertGreater(ref["unbiased"], ref["equal"])
        self.assertAlmostEqual(ref["unbiased"], .7249649401, places=9)
        r = a.old.db_to_r(5)
        for kind in ("unbiased", "equal", "optimal"):
            x, p = a.covariance(3, r, a.offset(3, r, kind))
            self.assertEqual(abs(x[0, 0]-p[0, 0]) < 1e-11, kind == "unbiased")
            self.assertAlmostEqual(a.fidelity(*a.noise(x, p, a.old.g_opt_n(3, r))), ref[kind], places=13)

    def test_distinguish_mixed_resource_from_conditioned_pair(self):
        case = a.thermal_example()
        self.assertAlmostEqual(case["optimal"]["eta"]**2, case["eta_squared_exact"], places=13)
        self.assertGreater(case["optimal"]["eta"], 1.)
        self.assertLess(case["optimal"]["fidelity"], .5)
        self.assertEqual(case["optimal"]["ET"], 0.)
        self.assertEqual(case["optimal"]["EF"], 0.)
        self.assertGreater(case["optimal"]["literal_eq3"], 0.)
        self.assertLess(max(case["min_pt_per_cut"]), .88)
        np.testing.assert_allclose(case["variance"], 2/math.e)
        self.assertEqual([x["difference"] < 0 for x in case["tails"]], [False, False, True, True, True])
        for row in case["tails"]:
            self.assertAlmostEqual(row["total"], row["integral"], places=14)
        lo, hi = case["interval_open_closed"]
        self.assertLess(lo, .25)
        self.assertGreater(hi, .25)
        self.assertAlmostEqual(a.network_case(3, hi, 1., 2.)["fidelity"], .5, places=13)
        self.assertGreater(a.network_case(3, hi+.001, 1., 2.)["fidelity"], .5)

    def test_equal_threshold_and_high_squeezing(self):
        b = a.boundaries()
        self.assertEqual(math.ceil(b["n_threshold"]), 30)
        self.assertGreater(b["n30_at_3db"], .5)
        self.assertLess(b["n30_at_3_5db"], .5)
        for db, z in zip(b["n30_crossings_db"], [2., 7/3]):
            self.assertAlmostEqual(db, 10*math.log10(z), places=11)
        self.assertLess(b["r1_zero_error"], 1e-11)
        r = a.residual(20.)
        self.assertAlmostEqual(r["stable"], r["decimal50"], places=12)
        self.assertLess(abs(r["exact_diff"]), 1e-11)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as td:
            metrics = a.run(Path(td)/"metrics.json")
        self.assertEqual([s["count"] for s in metrics["paths"].values()], [25]*5+[27,30,50,72])
        self.assertEqual(metrics["box_pass"], 304)
        self.assertEqual(metrics["fit_all_ticks_box_pass"], 304)
        self.assertEqual(metrics["within_five"], 303)
        self.assertEqual(metrics["printed_eq8_within_five"], 26)
        self.assertGreater(min(metrics["min_advantage"].values()), .0007)
        self.assertLess(metrics["bowen_eq27_error"], 1e-11)
        self.assertLess(metrics["network_figure_max_error"], 1e-11)
        self.assertTrue(metrics["tau_increasing"])
        self.assertLess(metrics["tau_max"]["exact_diff"], 1e-11)
        self.assertLess(metrics["tau_max"]["stable_diff"], 1e-11)
        for k, value in metrics["network_errors"].items():
            if not k.startswith("raw_"):
                self.assertLess(value, 1e-11, k)
        self.assertEqual(metrics["literal_separable_failures"], 14)


if __name__ == "__main__":
    unittest.main()
