import json
from pathlib import Path
import sys
import unittest

import numpy as np

CONTROL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CONTROL / "scripts"))
from encoding_order import basis, calculate, serial, synthesize, target


class EncodingOrderTests(unittest.TestCase):
    def test_asymmetric_target_on_unseen_points(self):
        x = np.array([-5.6, -0.7, 0.0, 0.2, 1.9, 7.4])
        coeff = np.array([0.1, 0.2, -0.3])
        angles = synthesize(coeff)
        self.assertEqual(angles.shape, (2, 3))
        np.testing.assert_allclose(serial(x, angles), 0.1+0.2*np.cos(x)-0.3*np.sin(x),
                                   atol=1e-10, rtol=0)

    def test_projection_is_orthogonal_on_paper_grid(self):
        metrics, (x, y, *projected) = calculate()
        for r, prediction in enumerate(projected, 1):
            np.testing.assert_allclose(basis(x, r).T @ (prediction-y), 0, atol=1e-12)
            self.assertLess(metrics["bounds"][r]["serial_max_projection_error"], 1e-10)
        self.assertGreater(abs(metrics["bounds"][1]["grid_floor"]-0.2), 0.01)
        self.assertGreater(metrics["bounds"][5]["caption_grid_floor"], 0.16)
        self.assertGreater(np.max(abs(target(x, True)-y)), 1)
        self.assertEqual([metrics["panels"][p]["terminal_hits"] for p in ("S5", "P5")], [1, 5])

    def test_projection_outside_bloch_range_cannot_be_synthesized(self):
        with self.assertRaisesRegex(ValueError, "amplitude bound"):
            synthesize(np.array([0., 1.1, 0.]))

    def test_archived_metrics_recompute(self):
        metrics, _ = calculate()
        path = CONTROL / "results/encoding-order-20261228/metrics.json"
        archived = json.loads(path.read_text())
        for section in metrics:
            for key, row in metrics[section].items():
                for field, value in row.items():
                    if field != "rot_angles":
                        self.assertAlmostEqual(value, archived[section][str(key)][field], places=12)
                if "rot_angles" in row:
                    grid = np.arange(23)*2*np.pi/23
                    np.testing.assert_allclose(serial(grid, row["rot_angles"]),
                                               serial(grid, archived[section][str(key)]["rot_angles"]),
                                               atol=1e-10, rtol=0)


if __name__ == "__main__":
    unittest.main()
