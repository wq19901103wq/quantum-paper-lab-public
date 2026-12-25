import csv
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import eisert_nems_entanglement as en


class EisertNEMS(unittest.TestCase):
    def test_uncoupled_and_sudden_switch(self):
        K0 = en.chain_K(4, 0.0)
        G0 = en.evolve_cm(K0, 1.3, 0.0)
        self.assertAlmostEqual(en.log_negativity_pair(G0, 0, 3, 4), 0.0, places=13)
        K8 = en.chain_K(8, 0.1, periodic=False)
        G8 = en.evolve_cm(K8, 1.4, 0.1)
        self.assertAlmostEqual(en.log_negativity_pair(G8, 0, 7, 8), 0.0, places=12)

    def test_independent_squeezed_states_are_separable(self):
        cm = np.diag([0.25, 0.5, 4.0, 2.0])
        self.assertAlmostEqual(en.log_negativity_pair(cm, 0, 1, 2), 0.0, places=12)

    def test_two_mode_squeezed_vacuum(self):
        r = 0.37
        a, b = math.cosh(2 * r), math.sinh(2 * r)
        cm = np.array([[a, b, 0, 0], [b, a, 0, 0], [0, 0, a, -b], [0, 0, -b, a]])
        self.assertAlmostEqual(en.log_negativity_pair(cm, 0, 1, 2), 2 * r, places=12)

    def test_direct_coupling_at_joint_quarter_period(self):
        # Frequencies sqrt(0.2) and 3*sqrt(0.2) both have zero cosine here.
        # Their q variances are 5 and 5/9, so the smaller PT eigenvalue is 1/3.
        K = np.array([[1.0, -0.8], [-0.8, 1.0]])
        cm = en.evolve_cm(K, math.pi / (2 * math.sqrt(0.2)), 0.4)
        self.assertAlmostEqual(en.log_negativity_pair(cm, 0, 1, 2), math.log(3), places=12)

    def test_damped_quench_relaxation(self):
        # The production covariance evolution must keep the vacuum steady for
        # an uncoupled oscillator and decay a hot state's excess energy at
        # exactly e^{-kappa t}; restoring the old momentum-only damping
        # matrix fails both checks, so they cover the regression.
        K1 = np.eye(2)
        for _t, G in en.damped_quench_G(K1, t_max=10.0, dt=0.01):
            np.testing.assert_allclose(G, np.eye(4), atol=1e-12)
        # hot uncoupled state Gamma = 3 I relaxes to I at rate kappa
        kappa, dt, steps = 1e-2, 0.1, 200
        G_final = None
        for _t, G in en.damped_quench_G(K1, t_max=dt * steps, dt=dt, kappa=kappa,
                                        G0=3.0 * np.eye(4)):
            G_final = G
        excess = (G_final - np.eye(4))[0, 0]
        self.assertAlmostEqual(excess, 2.0 * math.exp(-kappa * dt * steps), places=4)
        # kappa = 0 reproduces the exact quench dynamics
        K = en.chain_K(8, 0.3, periodic=True)
        ts0, vals0 = en.damped_quench_en(K, (0, 4), 8, t_max=5.0, dt=0.005, kappa=0.0)
        exact = [en.log_negativity_pair(en.evolve_cm(K, float(t), 0.3), 0, 4, 8) for t in ts0]
        np.testing.assert_allclose(vals0, exact, atol=1e-9)

    def test_eps_causality_zero_window(self):
        # The LIFO-correct parse keeps the periodic-chain noisy E_N exactly
        # zero below the propagation time (causality); a textual-order parse
        # would already be nonzero at t=0.1.
        cached = json.loads((en.BASE / "eps-curves.json").read_text())
        light = cached["CirculantNoisy.eps"][0]
        for x, y in zip(light["x"], light["upper_branch"]):
            if x > 6.0:
                break
            self.assertAlmostEqual(y, 0.0, places=6)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = en.run(Path(tmp) / "metrics.json")
            with (Path(tmp) / "comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
        self.assertFalse(res["paper_reproduced"])
        self.assertEqual(res["figure_status"]["fig3"]["status"], "missing_conditions")
        self.assertIn("markov_reference", res["fig3_assessment"])
        self.assertTrue(res["fig3_assessment"]["nbar_5GHz_10mK"] < 1e-9)
        self.assertTrue(res["local_checks"]["direct_coupling_threshold"]["passed"])
        for c in (0.1, 0.2, 0.3):
            curve = [r for r in rows if float(r["c"]) == c]
            self.assertIn(40.0, [float(r["t"]) for r in curve])
            self.assertEqual(float(curve[-1]["t"]), 50.0)
        low_c = res["fig1_summary"][0]
        self.assertAlmostEqual(low_c["open_max_t_le_6"], 0.0, places=12)
        self.assertGreater(low_c["open_max"], 0.0)
        self.assertGreater(low_c["open_first_peak_t"], 6.0)


if __name__ == "__main__":
    unittest.main()
