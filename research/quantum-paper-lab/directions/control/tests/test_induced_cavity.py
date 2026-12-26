"""Checks for the induced cavity and the measured-vs-normalized coupling distinction."""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import induced_cavity as q


class InducedCavity(unittest.TestCase):
    def test_scales_and_mixing(self):
        drive = np.array([-5., -1., 0., 5., 10.])
        delta, pe, length = q.bound(drive)
        np.testing.assert_allclose((delta-drive)*np.sqrt(delta), 2, atol=1e-10)
        # Coupling squared in beta units follows from the normalization of the photon.
        dc = drive+delta
        np.testing.assert_allclose(pe, (1+dc/np.sqrt(dc**2+16*np.sqrt(delta)))/2, atol=1e-10)
        self.assertAlmostEqual(length[1], 1503.68287993, places=7)
        self.assertAlmostEqual(pe[2], 2/3)
        self.assertTrue(np.all(np.diff(length) < 0))

    def test_distance_and_linewidth(self):
        for det in q.DETUNINGS:
            length = np.sqrt(q.ALPHA*q.EDGE/det)/np.pi
            r = np.arange(1, 56)
            y = q.coupling(r, det)
            np.testing.assert_allclose(y/q.coupling(0, det), q.spectral_envelope(length)[r],
                                       rtol=0, atol=1e-4)
            np.testing.assert_allclose(y/q.coupling(r, det, 4.56), 4.56/5)
        self.assertAlmostEqual(q.coupling(0, 400), 1.24441286, places=7)

    def test_cooperativity_and_localization(self):
        items = q.losses()
        self.assertEqual(items[2]["C_rounded"], 100)
        for item in items:
            self.assertLessEqual(item["scale_error"], 1e-12)
            self.assertAlmostEqual(item["loss_minimum"], item["prediction"], places=10)
        for upper in (False, True):
            self.assertAlmostEqual(q.localized(.001, upper)/q.localized(.008, upper), 4)
        self.assertEqual(q.raman_check()["xx_error"], 0)

    def test_envelope_and_design_units(self):
        extra = q.design_checks()
        self.assertLess(max(abs(item["difference"]) for item in extra["envelope"]), 1e-10)
        for item in extra["free_space"]+extra["bloch"]:
            length = item["wavelengths"]
            dc = 2*item["alpha"]*q.EDGE/(np.pi*length*item["cells_per_wavelength"])**2
            self.assertAlmostEqual(dc, 10*np.sqrt(q.EDGE/2e5/.005/length))
        self.assertGreater(extra["free_space"][0]["cells_per_wavelength"], 2.4)

    def test_all_original_series(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = q.run(Path(tmp)/"metrics.json")
        curves = result["curves"]
        for key in ("2b_delta", "2d_Pe", "2d_Pp", "2e_length", "4b_law", "4b_error", "S5_upper_posthoc"):
            self.assertEqual(curves[key]["points"], curves[key]["within"])
        self.assertEqual(curves["S5_lower"]["within"], 0)
        for det in q.DETUNINGS:
            self.assertEqual(curves[f"3i_reconstructed_{det}"]["within"], 15)
            shape = curves[f"3b_line_{det}_shape"]
            self.assertEqual(shape["points"], shape["within"])
        for rate, passed in (("5.0", 47), ("4.56", 61)):
            self.assertEqual(sum(curves[f"3b_line_{det}_{rate}"]["within"] for det in q.DETUNINGS), passed)


if __name__ == "__main__":
    unittest.main()
