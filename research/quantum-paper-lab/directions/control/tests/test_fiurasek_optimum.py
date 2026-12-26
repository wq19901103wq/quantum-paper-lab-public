from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from scipy.linalg import block_diag

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import fiurasek_optimum as f


class GaussianOptimum(unittest.TestCase):
    def test_negative_controls_need_phases(self):
        a, b = [2*f.old.tmsv_cm(x) for x in (.6, .43)]
        chi = f.joint(a, b)
        d = np.array([1., -.2, .4, -.7])
        for label in ("asymmetric", "phased"):
            g = f.pairs()[label]
            out, k, _ = f.bell(chi, g)
            ref, mean = f.precision(chi, g, d)
            np.testing.assert_allclose(out, ref, atol=1e-12, rtol=0)
            np.testing.assert_allclose(k@d, mean, atol=1e-12, rtol=0)
            wrong = f.err(out-f.precision(chi, g, d, False)[0])
            if label == "phased":
                self.assertGreater(wrong, .01)
            else:
                self.assertLess(wrong, 1e-12)
        other = f.pairs()["thermal"]
        self.assertGreater(f.err(f.feedback(chi, other, k)[0]-f.bell(chi, other)[0]), .01)

    def test_degenerate_and_active_splits(self):
        rng = np.random.default_rng(17)
        s = f.sympl(2, rng)
        product = block_diag(s@s.T, np.diag([3., 1/3]))
        self.assertLess(f.reduce_map(product)[2], 1e-10)
        a = f.sympl(3, rng)
        applied, _, residual, wrong = f.reduce_map(a@a.T)
        self.assertLess(residual, 1e-10)
        self.assertGreater(f.err(applied-wrong), .1)
        j = f.omega(2)
        np.testing.assert_allclose(applied@j@applied.T, j, atol=1e-12, rtol=0)

    def test_lmi_can_reject_gain(self):
        pair = f.pairs()["pure"]
        upper = f.optimum("pure", pair)
        self.assertAlmostEqual(upper["upper"], 1.2/np.log(2), places=11)
        self.assertGreaterEqual(f.bound_slack(pair, upper["nu"]), -1e-12)
        self.assertLess(f.bound_slack(pair, upper["nu"]+.01), -.009)
        self.assertLess(f.bound_slack(2*f.old.tmsv_cm(.8), upper["nu"]), -.05)

    def test_full_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = f.run(Path(tmp)/"metrics.json")
            self.assertTrue(data["paper_reproduced"])
            self.assertEqual(data["bell_outcomes"], 384)
            self.assertEqual((data["single"], data["double"]), (96, 96))
            self.assertLess(max(data["errors"].values()), 1e-9)
            self.assertGreater(data["above_tolerance"]["E_weak"], 100)
            self.assertGreater(data["negative_controls"]["no_message_err"], .1)
