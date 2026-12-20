import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import sorensen_molmer_gate as smg
import numpy as np


class SorensenMolmerGate(unittest.TestCase):
    def test_ideal_bell_state_and_table1(self):
        # K=2 fast gate: eta*Omega/(nu-delta) = 1/(2 sqrt(2)), closure at (nu-delta) tau = 4 pi.
        nu, delta, eta = 1.0, 0.95, 0.1
        Omega = (nu - delta) / (2.0 * math.sqrt(2.0) * eta)
        tau = 4.0 * math.pi / (nu - delta)
        F, G, A = smg.phase_space_path(tau, nu, delta, eta, Omega)
        self.assertAlmostEqual(abs(F), 0.0, places=13)
        self.assertAlmostEqual(abs(G), 0.0, places=13)
        self.assertAlmostEqual(A, -math.pi / 2.0, places=13)
        gg, ee, ge = smg.two_ion_density(tau, nu, delta, eta, Omega, nbar=2.0)
        self.assertAlmostEqual(smg.epr_fidelity(gg, ee, ge), 1.0, places=13)
        self.assertAlmostEqual(smg.gate_time_us(500, 0.05), 200.0, places=10)
        self.assertAlmostEqual(smg.gate_time_us(10000, 0.20), 2.5, places=10)

    def test_heating_and_lamb_dicke(self):
        xs = np.linspace(0.0, 1.0, 51)
        for x in xs:
            self.assertAlmostEqual(smg.heating_fidelity_many(2, x), smg.heating_fidelity_2ion(x), places=13)
        self.assertAlmostEqual(smg.lamb_dicke_fidelity(0.0), 0.5, places=14)
        peak = max(float(smg.lamb_dicke_fidelity(t)) for t in np.linspace(1.5, 2.3, 161))
        self.assertAlmostEqual(peak, 0.92, delta=0.005)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = smg.run(Path(tmp)/"metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertEqual(len(res["curve_stats"]), 5)
            self.assertGreater(res["curve_stats"][-1]["max_eps_units"], 80)
            for s in res["curve_stats"][:4]:
                self.assertLess(s["max_abs"], 0.004)


if __name__ == "__main__":
    unittest.main()
