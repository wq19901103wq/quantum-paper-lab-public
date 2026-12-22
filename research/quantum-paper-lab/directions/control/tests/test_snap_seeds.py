"""Verify the paired QKeras training seeds and the distinction between means and trials."""
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import snap_seeds as s
sys.path.pop(0)


class SnapSeedsTests(unittest.TestCase):
    def test_mapping(self):
        grid = {(seed, k):s.cell(s.DATA, seed, k) for seed in s.SEEDS for k in range(1, 9)}
        self.assertEqual(len(set(grid.values())), 40)
        self.assertEqual(sum(p.parent == s.snap_precision.ROOT for p in grid.values()), 9)
        for (seed, k), p in grid.items():
            if p.parent == s.snap_precision.ROOT:
                offset = int(p.name.split('repeat')[-1]) if 'repeat' in p.name else 0
                self.assertEqual(seed, s.SEED + k + offset)
            else:
                self.assertEqual(p.name, f'seed-{seed}-bits-{k}')

    def test_mean_is_not_a_per_seed_claim(self):
        y = np.tile([.5,.12,.02,.009,.006,.005,.004,.003], (5, 1))
        y[0, 3] = .01
        y[1, 7] = .0045
        stats = s.summarize(y)
        self.assertTrue(all(stats['mean_matches']))
        self.assertTrue(stats['mean_decreases'])
        self.assertEqual(stats['threshold_matches'][3], 4)
        self.assertEqual(stats['improvements'], [5,5,5,4])
        self.assertEqual(stats['all_conditions_seeds'], list(s.SEEDS[2:]))
        with self.assertRaises(ValueError):
            s.summarize(y[:-1])

    def test_old_validation_minimum_and_identical_initialization(self):
        stem = s.cell(s.DATA, s.SEEDS[0], 4)
        with np.load(stem.with_suffix('.npz')) as d:
            initial = d['ptq']
        row = s.read(stem, 4, initial)
        self.assertGreater(row['test'], .01)
        self.assertLess(row['test_unsquared'], .01)
        self.assertGreater(row['test_unsquared'], 1-np.sqrt(1-row['test']))
        with self.assertRaises(AssertionError):
            s.read(stem, 4, initial[::-1])
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'changed.json'
            r = json.loads(stem.with_suffix('.json').read_text())
            r['best_epoch'] = 50
            f.write_text(json.dumps(r))
            with self.assertRaises(ValueError):
                s.read(f.with_suffix(''), 4, initial)

    def test_archived_runs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'metrics.json'
            s.score(s.DATA, out)
            self.assertEqual(json.loads(out.read_text()), json.loads((s.DATA / out.name).read_text()))
            with (out.parent / 'scores.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 40)
            self.assertEqual(sum(row['source'].startswith('seed-') for row in rows), 31)
            for k in range(1, 9):
                sample = [r for r in rows if int(r['bits']) == k]
                self.assertEqual(tuple(int(r['seed']) for r in sample), s.SEEDS)
