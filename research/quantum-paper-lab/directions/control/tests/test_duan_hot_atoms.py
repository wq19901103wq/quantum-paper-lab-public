import csv
import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import duan_hot_atoms as dha
import numpy as np


class HotAtoms(unittest.TestCase):
    def test_ideal_pulse_normalization(self):
        for T, um in ((20.0, 3.0), (5.0, 20.0), (30.0, 2.0)):
            t = np.linspace(0, T, 20001)
            f = dha.ideal_pulse(t, T, um)
            self.assertAlmostEqual(float(np.trapz(f*f, t)), 1.0, places=12)
            self.assertLess(abs(f[0]), 0.05)
            # Tail beyond T for T=30, tw=6 is below 1e-6.
            if T == 30.0:
                self.assertLess(f[-1], 1e-4)

    def test_closed_system_norm_and_convergence(self):
        # Without spontaneous emission or detuning the norm is conserved.
        closed = dha.simulate(g=3.0, um=3.0, T=10.0, gamma_s=0.0,
                              n_modes=300, bandwidth=20.0)
        self.assertAlmostEqual(closed["p_spon"], 0.0, places=9)
        coarse = dha.simulate(g=3.0, um=2.0, T=30.0, delta=1.0,
                              n_modes=300, bandwidth=20.0)
        fine = dha.simulate(g=3.0, um=2.0, T=30.0, delta=1.0,
                            n_modes=1000, bandwidth=40.0)
        self.assertLess(abs(coarse["p_spon"]-fine["p_spon"]), 0.0003)
        self.assertLess(abs(coarse["p_mis"]-fine["p_mis"]), 0.0003)
        # Peak ratio Omega_m/g = 5 suppresses mode mismatch below 0.2% as stated for Fig. 6.
        strong = dha.simulate(g=6.0, um=5.0, T=20.0)
        self.assertLess(strong["p_mis"], 0.002)

    def test_reference_and_replay(self):
        ref = dha.load_reference()
        curves = dha.curves_by_name(ref)
        circles = [k for k in curves if k[0] == 4 and "circle" in k[1]]
        self.assertEqual(len(circles), 6)
        for fig in (2, 3, 5, 6, 7, 8):
            for (fig_no, name), (x, _) in curves.items():
                if fig_no == fig:
                    self.assertEqual(len(x), 256, (fig, name))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"metrics.json"
            r = dha.run(out)
            self.assertFalse(r["paper_reproduced"])
            self.assertTrue(r["ideal_curves_within_1pt"])
            self.assertLess(r["ideal_curves_max_abs"], 0.0003)
            for g in (2, 3, 4, 5, 6):
                row = r["scalar_checks"][f"P_spon_g{g}"]
                self.assertLess(abs(row["delta"]), 0.0003)
            s2 = r["scalar_checks"]
            self.assertAlmostEqual(s2["text_fig2_P_spon"]["computed"], 0.0403, places=4)
            self.assertAlmostEqual(s2["text_fig2_P_tran"]["computed"], 0.000397, places=6)
            self.assertTrue(s2["caltech_empirical_P_spon"]["passed"])
            self.assertTrue(s2["ref18_empirical_P_spon"]["passed"])
            with out.with_name("comparison.csv").open() as f:
                self.assertGreater(len(list(csv.DictReader(f))), 30)
            with out.with_name("curves.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 15*256)


if __name__ == "__main__":
    unittest.main()
