"""Action and temperature bounds for published MOT deployment traces."""
import csv
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mot_limits import RESULTS, TAIL, reward_ceiling, terminal
from mot_fig5a_compare import smooth


class MOTLimitsTests(unittest.TestCase):
    def test_same_convolution_edge(self):
        values = np.arange(100.)
        self.assertEqual(smooth(values)[-1], values[-TAIL:].mean())
        self.assertEqual(TAIL, 17)

    def test_continuous_extrema_and_negative_noise(self):
        # A knot-only maximum would miss -10.5. The coldest reachable knot is -22.
        det = -np.arange(9., 13.)
        env = SimpleNamespace(det_L=det, L_exp=1 - .1 * (det + 10.5)**2,
                              det_T=np.array([-15., -22., -30.]),
                              temperature=lambda x: 2 + abs(x + 22))
        np.testing.assert_allclose(reward_ceiling(env, 0, [-1., 2.]), [1., 2., .75])
        self.assertEqual(reward_ceiling(env, -13, [1.])[2], 0.)
        self.assertEqual(reward_ceiling(env, 49, [1.])[2], 0.)

    def test_actual_terminal_windows_and_ratios(self):
        base = RESULTS / "mot-limits-20261226"
        metrics = json.loads((base / "metrics.json").read_text())
        self.assertEqual(metrics["max_error_N_T_reward"], [0., 0., 0.])
        with (base / "episodes.csv").open() as f:
            samples = list(csv.DictReader(f))
        self.assertEqual(len(samples), 8 * 17)
        self.assertEqual(len(metrics["ratios"]), 8)
        for record in metrics["ratios"]:
            mode, rate = record["mode"], str(record["rate"])
            group = [s for s in samples if s["mode"] == mode and s["rate"] == rate]
            self.assertEqual(len(group), 17)
            ref = np.mean([s["reward"] for s in terminal(mode, "0")])
            actual = np.mean([s["reward"] for s in terminal(mode, rate)])
            self.assertAlmostEqual(actual / ref, record["local"])
            self.assertAlmostEqual(np.mean([float(s["upper"]) for s in group]) / ref,
                                   record["upper"])
            self.assertTrue(all(float(s["reward"]) <= float(s["upper"]) for s in group))
            self.assertLess(record["upper"], min(1, record["paper"]))


if __name__ == "__main__":
    unittest.main()
