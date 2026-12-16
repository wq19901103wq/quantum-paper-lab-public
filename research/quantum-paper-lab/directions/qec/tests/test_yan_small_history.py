"""Recompute the historical Small MLP numbers separately from Fig. 3a (Large)."""
import json
from pathlib import Path
from statistics import mean
import unittest

RESULTS = Path(__file__).resolve().parents[1] / 'results'


class TestSmallMLP(unittest.TestCase):
    def test_history(self):
        for folder, distance, shots, chosen, final, matching in [
            ('author-neural-d3-100k-20261102', 3, 100000, 1.8107, 1.7853, 1.670),
            ('author-neural-d3-500k-20261102', 3, 500000, 1.5267, 1.5160, 1.670),
            ('author-neural-d5-100k-20261216', 5, 100000, 9.4520, 9.7900, 1.358),
        ]:
            with self.subTest(folder=folder):
                path = RESULTS / folder
                sig = json.loads((path / 'run.json').read_text())['signature']
                self.assertEqual((sig['distance'], sig['train_shots'], sig['ratio']),
                                 (distance, shots, 0.5))
                rows = json.loads((path / 'records.json').read_text())
                self.assertEqual([r['seed'] for r in rows], [17, 29, 43])
                # Table 4. Input projection, 12 residual linears, output.
                width = int(1024 * sig['ratio'])
                inputs = distance * (distance**2 - 1)
                params = width * (inputs + 3 + 12 * (width + 3) + 1) + 1
                for r in rows:
                    self.assertEqual((r['model'], r['parameters']), ('mlp', params))
                    self.assertEqual(r['sets']['selection']['mwpm_errors'] / 500, matching)
                for split, target in [('selection', chosen), ('final', final)]:
                    values = [r['sets'][split] for r in rows]
                    self.assertEqual({v['shots'] for v in values}, {50000})
                    self.assertAlmostEqual(mean(v['errors'] / 500 for v in values),
                                           target, places=4)

    def test_log_axes(self):
        # Published p. 7, MLP diamonds, then MWPM dashes. Values in percent.
        for low, high, ordinates, expected in [
            (1.4, 2, [118.207188, 118.207188 + .37422 * 86.638123, 120.860782],
             [1.6767, 1.4840, 1.6600]),
            (1, 8, [74.206026, 151.765741], [7.5167, 1.3700]),
        ]:
            for y, target in zip(ordinates, expected):
                fraction = (166.108845 - y) / (166.108845 - 71.366819)
                self.assertAlmostEqual(low * (high / low)**fraction, target, places=4)
