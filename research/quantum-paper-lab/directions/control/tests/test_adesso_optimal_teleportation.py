import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import adesso_optimal_teleportation as aot
import numpy as np


class AdessoOptimalTeleportation(unittest.TestCase):
    def test_entropy_vacuum_boundary_and_nearby_values(self):
        # Independently evaluate the defining x log(x) expression, with 0 log 0 = 0.
        def reference(x):
            p, q = (1 + x) ** 2 / (4 * x), (1 - x) ** 2 / (4 * x)
            return p * math.log(p) - (q * math.log(q) if q else 0.0)

        for x in (1.0, 1.0 - 1e-8, 1.0 + 1e-8, 0.7):
            self.assertAlmostEqual(aot.entropy_f(x), reference(x), places=14)
        self.assertEqual(aot.entropy_f(1.0), 0.0)

    def test_two_user_and_limits(self):
        self.assertAlmostEqual(float(aot.fidelity_opt(2, 0.0)), 0.5, places=14)
        self.assertAlmostEqual(float(aot.fidelity_opt(50, 30.0)), 1.0, places=12)
        self.assertAlmostEqual(aot.d_opt_2(4.0, 1.0), 0.25 * math.log(4.0), places=14)
        self.assertAlmostEqual(float(aot.eta_n(2, 0.7, 2.0, 0.5)), math.sqrt(1.0) * math.exp(-1.4), places=14)

    def test_entanglement_relations(self):
        r = 0.6
        eta = float(aot.eta_n(2, r))
        ef = aot.entanglement_of_formation_symmetric(eta)
        et = aot.entanglement_of_teleportation(2, r)
        self.assertAlmostEqual(ef, aot.entropy_f((1.0 - et) / (1.0 + et)), places=13)
        self.assertEqual(aot.contangle_from_et(0.0), 0.0)
        self.assertGreater(aot.contangle_from_et(0.8), aot.contangle_from_et(0.5))

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = aot.run(Path(tmp)/"metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertTrue(res["main_curves_reproduced"])
            self.assertTrue(res["inset_optimal_reproduced"])
            self.assertFalse(res["inset_nonoptimal_resources_compared"])
            self.assertEqual(len(res["curve_stats"]), 8)
            for s in res["curve_stats"]:
                self.assertLess(s["max_abs"], 0.0035)


if __name__ == "__main__":
    unittest.main()
