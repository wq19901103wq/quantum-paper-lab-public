"""Verify the frozen Fig. 5 comparison from numeric archives alone."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

path = Path(__file__).resolve().parents[1]/'scripts/ensemble_holdout.py'
spec = importlib.util.spec_from_file_location('holdout', path)
h = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h)


class HoldoutTests(unittest.TestCase):
    def test_moments_against_direct_estimates(self):
        rng = np.random.default_rng(7)
        estimates = rng.normal(size=(40, 2, 10000))
        err = estimates-h.DELTA[:, None, None]
        blocks = err.reshape(40, 2, 100, 100)
        summary = np.stack((blocks.mean(-1), (blocks**2).mean(-1)), axis=1)
        rmse, var = h.scores(summary)
        np.testing.assert_allclose(rmse, np.sqrt((err**2).mean(-1)+1e-8), atol=1e-13, rtol=0)
        np.testing.assert_allclose(var, estimates.var(-1), atol=1e-13, rtol=0)
        with self.assertRaises(ValueError):
            h.decomposition(blocks)
        gaps = h.decomposition(summary)
        direct = np.diff((err**2).mean(axis=2), axis=1).mean()
        self.assertAlmostEqual(gaps['mse'], direct)
        self.assertAlmostEqual(gaps['bias_squared']+gaps['variance'], direct)
        self.assertNotAlmostEqual(rmse.mean(0)[0], np.sqrt((err[:, 0]**2).mean()))

    def test_bootstrap_pairs_and_ties(self):
        blocks = np.zeros((40, 2, 2, 100))
        blocks[:, 1] = np.arange(100)
        self.assertEqual(h.summarize(h.scores(blocks))['lower_rmse'], 0)
        np.testing.assert_array_equal(h.paired_intervals([blocks], 60), [[0., 0.]])
        blocks[:, 1, 1] += 1
        a, b = h.paired_intervals([blocks, blocks[:, :, ::-1]], 60)
        np.testing.assert_allclose(a, -b[::-1])
        self.assertGreater(a[0], 0)

    def test_invalid_blocks_and_incomplete_pairs(self):
        blocks = np.zeros((40, 2, 2, 100))
        with self.assertRaises(ValueError):
            h.scores(blocks[:-1])
        for value in (np.nan, 1.):
            blocks[0, 0, 0, 0] = value
            with self.assertRaises(ValueError):
                h.scores(blocks)
        with tempfile.TemporaryDirectory() as tmp:
            np.savez(Path(tmp)/'blocks.npz', author=blocks)
            with self.assertRaisesRegex(ValueError, 'all three'):
                h.run(Path(tmp), Path(tmp)/'metrics.json')

    def test_replay_and_numeric_checks(self):
        meta = json.loads((h.ARCHIVE/'simulation.json').read_text())
        self.assertEqual(meta['shape'], [40, 10000, 48])
        np.testing.assert_allclose([s['delta'] for s in meta['simulation']], h.DELTA)
        for s in meta['simulation']:
            self.assertLess(s['operator_error'], 1e-11)
            self.assertLess(s['inverse_error'], 1e-6)
        for key in h.NAMES:
            checks = meta['max_abs_forward'][key]
            self.assertEqual(len(checks), 11)
            self.assertLess(max(checks), 2e-5)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'metrics.json'
            h.run(h.ARCHIVE, out)
            data = json.loads(out.read_text())
            with out.with_name('comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 320)
            for key, count, var, robust in zip(h.NAMES, (33, 17, 17, 13), (28, 14, 19, 16),
                                              (40, 40, 40, 37), strict=True):
                group = data['groups'][key]
                stats = group['fresh']
                self.assertEqual(stats['lower_rmse'], count)
                self.assertEqual(stats['lower_variance'], var)
                self.assertEqual(stats['below_noise'][1], robust)
                low, high = group['paired_rmse_gap_ci95']
                self.assertLess(low, stats['rmse_gap'])
                self.assertLess(stats['rmse_gap'], high)
                self.assertTrue(high < 0 if key == 'author' else low > 0)
