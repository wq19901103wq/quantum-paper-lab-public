"""Checks of Fig. 5 middle independent of the original PDF and Poppler."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))
from fujii_middle import DELAYS, VIRTUAL_NODES, features, hamiltonian, scores, targets
from fujii_middle_compare import compare
from fujii_middle_reference import recover


class FujiiMiddleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = ROOT/"results/fujii-middle-20261214"
        cls.trials = json.loads((cls.archive/"trials.json").read_text())["trials"]
        cls.paper = json.loads((cls.archive/"paper.json").read_text())

    def test_inverse_bilinear_grid(self):
        knots = np.random.default_rng(8).uniform(1, 21, (6, 11))
        cells = np.empty((50, 100))
        for i, j in np.ndindex(cells.shape):
            a, y = divmod(i, 10)
            b, x = divmod(j, 10)
            y, x = (y + .5)/10, (x + .5)/10
            cells[i, j] = ((1-y)*((1-x)*knots[a,b] + x*knots[a,b+1])
                           + y*((1-x)*knots[a+1,b] + x*knots[a+1,b+1]))
        estimate, residual = recover(cells)
        np.testing.assert_allclose(estimate, knots, rtol=0, atol=1e-12)
        self.assertLess(residual, 1e-12)

    def test_subsampling_uses_segment_ends(self):
        rng = np.random.default_rng(133)
        h, _ = hamiltonian(rng, False)
        bits = rng.integers(2, size=24)
        for tau in (.125, 1., 128.):
            full, _ = features(h, bits, 3, False, tau, 50)
            for v in VIRTUAL_NODES:
                direct, _ = features(h, bits, 3, False, tau, v)
                step = 50//v
                np.testing.assert_allclose(full[:, step-1::step], direct, rtol=0, atol=1e-12)

    def test_all_delays_against_explicit_windows_and_simple_regression(self):
        bits = np.random.default_rng(11).integers(2, size=5000)
        windows = np.lib.stride_tricks.sliding_window_view(bits, 501)[500:, ::-1]
        output = targets(bits, DELAYS)
        np.testing.assert_array_equal(output[:, :501], windows)
        np.testing.assert_array_equal(output[:, 501:], np.cumsum(windows, axis=1) % 2)
        # For one predictor, nonzero slope and an intercept, the test R² is
        # the squared correlation with the predictor, irrespective of slope.
        x = np.random.default_rng(19).normal(size=4000)
        value = scores(x, output)
        for key, task in zip(("STM", "PC"), np.hsplit(output, 2)):
            r2 = np.array([np.corrcoef(x[-1000:], y)[0,1]**2 for y in task[-1000:].T])
            self.assertAlmostEqual(value[key]["total"], r2.sum() - 501*r2[-1], places=10)
            self.assertAlmostEqual(value[key]["delay_zero"], r2[0] - r2[-1], places=10)

    def test_missing_and_repeated_trials(self):
        for bad in (self.trials[:-1], self.trials[:-1] + [self.trials[0]]):
            with self.assertRaises(ValueError):
                compare(bad, self.paper)

    def test_two_panels_and_caption_subset(self):
        metrics = compare(self.trials, self.paper)
        archived = json.loads((self.archive/"metrics.json").read_text())
        for task, total, caption in (("STM", 54, 42), ("PC", 14, 14)):
            curves = metrics["results"][task]["curves"]
            for scope, expected in (("full", total), ("caption", caption)):
                self.assertEqual(sum(c[scope]["within_limit"] for c in curves.values()), expected)
                self.assertEqual([v for v,c in curves.items() if c[scope]["passed"]],
                                 ["V5"] if task == "STM" else [])
            for v, curve in curves.items():
                saved = archived["results"][task]["curves"][v]
                self.assertEqual(len(curve["points"]), 11)
                for p, ref in zip(curve["points"], saved["points"], strict=True):
                    for key in ("tau", "paper", "local", "local_sd", "delta", "limit"):
                        self.assertAlmostEqual(p[key], ref[key], places=12)


if __name__ == "__main__":
    unittest.main()
