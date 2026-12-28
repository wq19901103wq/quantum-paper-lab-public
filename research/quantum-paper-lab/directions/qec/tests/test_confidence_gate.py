"""Regression tests for the observable, the split and the routing budget."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from gate_train import jobs, circuit, key, match, sample, stream
from gate_eval import route
from gate_budget import at_count
from gate_compare import write

OUT = ROOT/'results/confidence-gate-20261229'


class TestGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = json.loads((OUT/'metrics.json').read_text())
        cls.b = json.loads((OUT/'budget.json').read_text())

    def test_strict_threshold_and_bad_teacher(self):
        y = np.array([0, 0, 0])
        r = route(y, np.array([1, 0, 1]), np.array([.95, .94, .51]), np.array([0, 1, 0]), .95)
        self.assertEqual((r['sent'], r['fixed'], r['introduced']), (2, 1, 1))
        self.assertEqual((r['wrong'], r['disagree']), (2, 1))

    def test_equal_scores(self):
        r = at_count(np.zeros(3), np.array([0, 1, 1]), np.array([.5, .5, .8]), np.array([1, 0, 0]), 1)
        self.assertEqual((r['best_tie'], r['wrong'], r['worst_tie']), (1, 3, 3))

    def test_graphs(self):
        for d, lines in zip((3, 5, 7, 9, 11), (80, 144, 240, 368, 528)):
            for mode in ('paper', 'repo'):
                c = circuit(mode, d, 10)
                self.assertEqual(c.num_detectors, d*(d*d-1))
                self.assertEqual(c.num_observables, 1)
                self.assertEqual(len(str(c).splitlines()), lines+3*(mode == 'paper'))

    def test_counterexample(self):
        row = self.a['scores']['paper-d7-p10-s44']['held']
        c = circuit('paper', 7, 10)
        x, y = sample(c, 50_000, stream(7, 10, 44, 1))
        e = row['example']
        i = e['index']
        self.assertEqual(np.flatnonzero(x[i]).tolist(), e['detectors'])
        self.assertEqual(y[i], e['nn'])
        self.assertNotEqual(match(c, x[i:i+1])[0], y[i])
        self.assertEqual(match(c, x[i:i+1], True)[0], y[i])

    def test_training(self):
        self.assertEqual(set(self.a['fits']), {key(*j) for j in jobs()})
        self.assertEqual(len(self.a['fits']), 43)
        for k, fit in self.a['fits'].items():
            losses = [v['validation_loss'] for v in fit['history']]
            self.assertEqual(fit['best_epoch'], 1+int(np.argmin(losses)))
            self.assertEqual(fit['val_loss'], min(losses))
            self.assertLessEqual(len(losses), 30)
            if k in self.a['scores']:
                r = self.a['scores'][k]
                self.assertNotEqual(r['held']['stim_seed'], fit['stim_seed'])
                if 'file' in r:
                    self.assertEqual(r['file']['stim_seed'], fit['stim_seed'])
                    self.assertEqual(r['file']['mwpm_wrong'], fit['mismatches'])

    def test_pairing(self):
        for k, groups in self.b.items():
            for g, s in groups.items():
                r = s['threshold']
                self.assertEqual(r['wrong'], s['nn_wrong']-r['fixed']+r['introduced'])
                self.assertEqual(r['wrong'], s['nn_wrong']-r['sent_nn_wrong']+r['sent_mwpm_wrong'])
                self.assertEqual([v['sent'] for v in s['budgets']], [3093, 3095])
                if g == 'held':
                    self.assertEqual(r, self.a['scores'][k]['held']['gate'][-1])
                    self.assertEqual(len(set(round(b['threshold'], 2)
                                             for b in self.a['scores'][k]['held']['gate'])), 5)

    def test_grid(self):
        for mode in ('paper', 'repo'):
            cells = [v for v in self.a['grids'] if v['mode'] == mode]
            self.assertEqual(len(set((r['d'], r['p']) for r in cells)), 30)
            self.assertEqual(len({t['stim_seed'] for r in cells for t in r['trials']}), 180)

    def test_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp)/'t.csv'
            write(OUT/'metrics.json', csv_path)
            self.assertEqual(csv_path.read_bytes(), (OUT/'comparison.csv').read_bytes())
            with csv_path.open() as f:
                rows = list(csv.reader(f))[1:]
            self.assertEqual(len({tuple(r[:4]) for r in rows}), 354)
            self.assertEqual(len(rows), 1306)
            for r in rows:
                self.assertEqual(float(r[6])-float(r[4]), float(r[7]))


if __name__ == '__main__':
    unittest.main()
