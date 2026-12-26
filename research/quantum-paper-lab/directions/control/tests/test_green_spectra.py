"""Cross-check propagation phases, normal modes and the digitized figures."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from scipy.linalg import expm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import green_spectra as g


class GreenSpectra(unittest.TestCase):
    def test_phase_order_and_reference_plane(self):
        x = np.linspace(-5, 5, 101)
        phase = np.array([4.3, .5, 2.1, 1.4])
        t, r, prod = g.scattering(x, phase)
        a, b = g.cascade(x, phase)
        self.assertLess(np.max(abs(t-prod)), 1e-12)
        self.assertLess(np.max(abs(a-t)+abs(b-r)), 1e-12)
        self.assertLessEqual(np.max(abs(t)**2+abs(r)**2), 1+1e-12)
        p, q, _ = g.scattering(x, phase+.3+2*np.pi*np.arange(len(phase)))
        self.assertLess(np.max(abs(p-t)+abs(q-r*np.exp(.6j))), 1e-12)
        self.assertGreater(np.max(abs(g.scattering(x, np.sort(phase))[0]-t)), .1)

    def test_mirror(self):
        x = np.linspace(-25, 25, 501)
        t, r, _ = g.scattering(x, np.pi*np.arange(20))
        self.assertLess(np.max(abs(r+10j/(x+10.5j))), 1e-12)
        self.assertLess(np.max(abs(t-1-r)), 1e-12)

    def test_three_level(self):
        a, b = g.eit(np.linspace(-6, 6, 601))
        self.assertLess(max(abs(a-b)), 1e-12)
        self.assertEqual(b[300], 1)
        for n in range(2, 11):
            for spacing in (.25, .5):
                trace, prediction = g.dispersion(n, spacing)
                self.assertLess(max(abs(trace-prediction)), 1e-12)

    def test_exchange(self):
        time = np.linspace(0, 6, 61)
        rate = np.array([[0, 1], [1, 0]])*(-3j-.075)*np.exp(-.025)-np.eye(2)*.325
        exact = np.array([abs(expm(t*rate)[:, 0])**2 for t in time])
        np.testing.assert_allclose(g.populations(time), exact, atol=1e-12, rtol=0)
        np.testing.assert_allclose(g.populations(time, False)[:, 0], np.exp(-.65*time), atol=1e-12)

    def test_spectra_and_residuals(self):
        with tempfile.TemporaryDirectory() as tmp:
            m = g.run(Path(tmp)/"metrics.json")
        self.assertTrue(m["random"]["phase"]["consistent"])
        self.assertTrue(m["random"]["one_period"]["consistent"])
        self.assertGreater(m["random"]["one_period"]["peak_mean_R"], .5)
        self.assertLess(m["random"]["phase"]["peak_mean_R"], .26)
        self.assertEqual(sum(m["missing_markers"].values()), 5)
        for tag, item in m["curves"].items():
            if tag in ("6independent1", "7bwide", "7bnarrow"):
                self.assertLess(item["within"], item["points"])
            else:
                self.assertEqual(item["within"], item["points"], tag)
        self.assertEqual(m["curves"]["5EIT"]["points"], 667)
        self.assertEqual(m["curves"]["3Rregular"]["points"], 456)
        self.assertEqual(m["curves"]["6independent1"]["within"], 24)
        for errors in m["amplitude_errors"].values():
            self.assertLess(max(errors.values()), 1e-12)


if __name__ == "__main__":
    unittest.main()
