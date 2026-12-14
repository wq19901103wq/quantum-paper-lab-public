"""Run with python3 -B -m unittest discover -s .../tests -p test_zhang_teleport.py."""
import importlib.util
from pathlib import Path
import sys
import unittest

SPEC = importlib.util.spec_from_file_location(
    "zhang_teleport", Path(__file__).resolve().parents[1] / "scripts/zhang_teleport.py")
zt = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = zt
SPEC.loader.exec_module(zt)


class TeleportTests(unittest.TestCase):
    def test_classical_boundary(self):
        result = zt.evaluate(0, 0, zt.IDEAL)
        self.assertAlmostEqual(result["variance_x"], 3)
        self.assertAlmostEqual(result["fidelity"], .5)
        self.assertAlmostEqual(result["alice_x_db"], 0)

    def test_ideal_squeezed_solution(self):
        # Independent ideal closed form F=1/(1+exp(-2r)).
        for db in (2, 4, 6, 10):
            result = zt.evaluate(-db, db, zt.IDEAL)
            self.assertAlmostEqual(result["fidelity"], 1/(1+zt.linear(-db)))

    def test_no_entanglement_cancels_bob_and_victor_losses(self):
        result = zt.evaluate(0, 0, zt.Optics())
        expected = 1 + 2/(.990**2*.988)
        self.assertAlmostEqual(result["variance_x"], expected)

    def test_prediction_reference_and_paper_rounding(self):
        result = zt.metrics()
        self.assertTrue(result["comparison"]["passed"])
        bob = result["prediction_bob_reference"]
        self.assertEqual(round(bob["fidelity"], 2), .69)
        self.assertEqual(round(bob["noise_x_db"], 2), 2.82)
        self.assertLess(result["prediction_victor_reference"]["fidelity"], bob["fidelity"])

    def test_asymmetric_detectors(self):
        optics = zt.replace(zt.IDEAL, alpha_ap=.8)
        result = zt.evaluate(0, 0, optics)
        self.assertAlmostEqual(result["variance_x"], 3)
        self.assertAlmostEqual(result["variance_p"], 3.5)
        self.assertAlmostEqual(result["fidelity"], 2/(18**.5))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            zt.Optics(alpha_v=0)
        with self.assertRaises(ValueError):
            zt.fidelity(float("nan"), 1)
        with self.assertRaises(ValueError):
            zt.victor_variance(1, 1, zt.IDEAL, quadrature="q")


if __name__ == "__main__":
    unittest.main()
