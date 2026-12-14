from collections import Counter
import json
from pathlib import Path
import sys
import unittest

import pymatching

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import yan_si1000 as y


class Table20Tests(unittest.TestCase):
    def test_noise_slots_and_rounds(self):
        for d in (5, 7):
            c = y.circuit(d, .004)
            self.assertEqual((c.num_detectors, c.num_observables), (d*(d*d-1), 1))
            ops = Counter((op.name, op.gate_args_copy()[0]) for op in c.flattened()
                          if op.name.startswith(('DEPOLARIZE', 'X_ERROR')))
            self.assertEqual(ops, {('DEPOLARIZE2', .004): 4*d, ('DEPOLARIZE1', .004): 2*d,
                                   ('DEPOLARIZE1', .008): d, ('X_ERROR', .008): d+2,
                                   ('X_ERROR', .020): d+1})

    def test_zero_noise_and_tail(self):
        c = y.circuit(5, 0.)
        matching = pymatching.Matching.from_detector_error_model(
            c.detector_error_model(decompose_errors=True))
        self.assertEqual(y.trial(c, matching, 11, 10_001),
                         dict(shots=10_001, errors=0, seed=11, ler_pct=0.))

    def test_all_rows(self):
        data = json.loads((ROOT/'results/yan-si1000-20261215/metrics.json').read_text())
        self.assertEqual(data['shots'], 34_500_000)
        self.assertEqual(len(data['rows']), 8)
        seeds = set()
        for i, row in enumerate(data['rows']):
            trials = row.pop('trials')
            seeds.update(t['seed'] for t in trials)
            self.assertEqual(row, y.summary(5 if i < 4 else 7, 4-i%4, trials))
            self.assertAlmostEqual(row['mean_pct'],
                                   100*sum(t['errors'] for t in trials)/(3*trials[0]['shots']))
        self.assertEqual(len(seeds), 24)

    def test_incomplete_or_duplicate(self):
        ts = [dict(seed=i, errors=0, shots=50_000) for i in range(3)]
        self.assertFalse(y.summary(5, 4, ts)['within'])
        for rows in (ts[:2], [ts[0]]*3, ts[:2]+[dict(ts[2], shots=49_999)]):
            with self.assertRaises(ValueError):
                y.summary(5, 4, rows)
