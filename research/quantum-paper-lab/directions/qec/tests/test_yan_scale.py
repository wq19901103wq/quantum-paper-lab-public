"""A good partial run, a tie and replicated predictions must not inflate the comparison."""
import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from yan_scale import compare, crossover, differences, selected


def trace(updates):
    rows = []
    for i in range(1, 101):
        step = i*updates - 1
        lr = (.0005*(step+1)/(5*updates) if i <= 5 else
              .000001 + .000499*(1+math.cos(math.pi*min(1, (step/updates-5)/75)))/2)
        rows.append(dict(shots=500000, seed=17, epoch=i, step=step+1, errors=805,
                         best_epoch=1, patience=i-1, lr=lr, loss=.1, selection_loss=.1))
    return rows


class ScaleTest(unittest.TestCase):
    def test_stopping_and_tail(self):
        rows = trace(16)
        self.assertEqual(selected(rows, 500000, 17), (1, 805))
        for bad in [rows[:-1], rows+rows[:1], trace(15)]:
            with self.assertRaises(ValueError):
                selected(bad, 500000, 17)
        rows[-1].update(best_epoch=100, patience=0)
        with self.assertRaises(ValueError):
            selected(rows, 500000, 17)

    def test_numerical_tolerance_does_not_imply_crossover(self):
        rows = compare(500000, [1.671]*3, 1.67)
        self.assertTrue(rows[0]['within'] and rows[-1]['within'])
        self.assertGreater(rows[0]['local_pct'], rows[-1]['local_pct'])
        self.assertAlmostEqual(rows[0]['paper_pct'], 1.484009, places=6)

    def test_paired_uncertainty_uses_shots(self):
        d = differences({'mwpm':np.zeros((1,4)), 100000:np.ones((3,4)),
                         500000:np.tile([0,0,0,1], (3,1))})
        row = d['500k_minus_mwpm']
        self.assertEqual(row['counts_minus3_to_3'], [0,0,0,3,0,0,1])
        self.assertAlmostEqual(row['sample_se_pp'], 25.)

    def test_equal_total_is_not_a_win(self):
        base = np.zeros((1, 50000), dtype=bool)
        base[0, :835] = True
        small = np.repeat(base, 3, axis=0)
        small[0, 835] = True
        big = small.copy()
        big[0, 0] = False
        self.assertEqual((small.sum(), big.sum(), 3*base.sum()), (2506, 2505, 2505))
        d = differences({'mwpm':base, 100000:small, 500000:big})
        self.assertEqual(d['500k_minus_mwpm']['delta_pp'], 0)
        self.assertEqual(d['500k_minus_mwpm']['error_count_delta'], 0)
        self.assertFalse(crossover(d))
        big[0, 1] = False
        self.assertTrue(crossover(differences({'mwpm':base, 100000:small, 500000:big})))

    def test_population_sums_and_original_predictions(self):
        from yan_scale import HERE, read
        pop = read(HERE/'population/metrics.json')
        for size, entry in pop['by_size'].items():
            self.assertEqual([r['seed'] for r in entry['models']], [17, 29, 43])
            for model in entry['models']:
                job = HERE/size/f"mlp-seed{model['seed']}"
                self.assertEqual(model['epoch'], read(job/'metrics.json')['best_epoch'])
                self.assertEqual(model['changed'], {'selection': 0, 'final': 0})
                self.assertAlmostEqual(model['seen_pp'] + model['novel_pp'],
                                       model['population_pct'] - pop['mwpm_pct'], places=10)
            self.assertAlmostEqual(entry['mean']['population_pct'],
                                   np.mean([r['population_pct'] for r in entry['models']]))
        self.assertTrue(pop['crossover'])
