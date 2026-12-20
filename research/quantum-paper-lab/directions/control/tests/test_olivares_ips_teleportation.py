import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import olivares_ips_teleportation as ol


class OlivaresIPSTeleportation(unittest.TestCase):
    def test_fock_series_converges_to_independent_closed_form(self):
        for te in (0.5, 0.8, 0.9):
            for x in (0.1, 0.2, 0.5):
                exact = ol.fidelity_ips(x, te)
                s22 = ol.fidelity_ips_series(x, te, n_max=22)
                s32 = ol.fidelity_ips_series(x, te, n_max=32)
                s48 = ol.fidelity_ips_series(x, te, n_max=48)
                self.assertLess(abs(s48 - exact), 1e-9, (te, x, s48, exact))
                self.assertLess(abs(s48 - s32), 1e-9, (te, x, s48, s32))
                self.assertLessEqual(abs(s48 - s32), abs(s32 - s22) + 1e-13)

    def test_effective_transmissivity_and_limits(self):
        self.assertAlmostEqual(ol.tau_eff(0.99, 0.9), 0.991, places=12)
        for x in (0.2, 0.6, 0.95):
            self.assertAlmostEqual(ol.fidelity_ips(x, 0.0), 0.5, places=10)
            self.assertAlmostEqual(ol.fidelity_ips(0.0, 0.9), 0.5, places=10)
            self.assertGreater(ol.fidelity_ips(x, 1.0), ol.fidelity_twb(x))
        self.assertTrue(all(ol.fidelity_ips(float(x), 0.5) < ol.fidelity_twb(float(x))
                            for x in (0.05, 0.3, 0.7, 0.95)))

    def test_thresholds_and_secure_window(self):
        xth, x23 = ol.thresholds(0.8)
        self.assertAlmostEqual(xth, 0.566992, places=5)
        self.assertGreater(xth, 1.0 / 3.0)
        self.assertGreater(xth, x23)
        self.assertAlmostEqual(ol.fidelity_ips(x23, 0.8), 2.0 / 3.0, places=10)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ol.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertFalse(all(res["checks"].values()))
            self.assertTrue(all(res["checks"][key] for key in res["checks"] if key != "fig4_digitized_curve_agreement"))
            self.assertIsNone(res["threshold_checks"][0]["x_th"])
            self.assertIsNone(res["threshold_checks"][0]["x_2_3"])
            self.assertFalse(res["checks"]["fig4_digitized_curve_agreement"])
            self.assertIn("Fig. 4 digitized curve comparison", res["incomplete_main_targets"])
            json.loads((Path(tmp) / "metrics.json").read_text(), parse_constant=lambda value: self.fail(value))


if __name__ == "__main__":
    unittest.main()
