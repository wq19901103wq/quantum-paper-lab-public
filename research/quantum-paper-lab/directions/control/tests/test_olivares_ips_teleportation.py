import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import olivares_ips_teleportation as ol


class OlivaresIPSTeleportation(unittest.TestCase):
    def test_closed_form_vs_fock_series(self):
        for te in (0.5, 0.8, 0.9):
            for x in (0.1, 0.2, 0.5):
                self.assertAlmostEqual(ol.fidelity_ips(x, te), ol.fidelity_ips_series(x, te), delta=1e-8)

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
            self.assertTrue(res["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
