"""Schier 表 II 的时间边界、输入配对与未交付结果。"""
import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import rlions_deadline as d
sys.path.pop(0)


class DeadlineTests(unittest.TestCase):
    def test_first_batch_and_boundary(self):
        ends = np.array([.1, .125, .2])
        steps = np.array([9, 6, 4])
        self.assertEqual(d.select(ends, steps, .09, 'table'), 9)
        self.assertIsNone(d.select(ends, steps, .1, 'strict_100ms'))
        self.assertEqual(d.select(ends, steps, .125, 'table'), 9)
        self.assertEqual(d.select(ends, steps, .125, 'matched'), 6)
        self.assertIsNone(d.select(ends, steps, .09, 'matched'))

    def test_dont_skip_a_slow_batch(self):
        ends = np.cumsum([.07, .04, .01])
        self.assertEqual(d.select(ends, np.array([9, 7, 4]), .1, 'matched'), 9)
        self.assertEqual(d.limits(1.5), (.1, .1, 1.5, 1.5))

    def test_initial_stacks_must_match(self):
        base = dict(circuit=[[1, 0]], chip_state=dict(spam=[], storage=[], temp_storage=[0, 1],
                    compute=[]), compiler_movements=[7, 7], compile_time=.2)
        other = dict(base, chip_state=dict(spam=[], storage=[], tempstorage=[0, 1], compute=[]))
        self.assertEqual(d.paired('p', base, other)['ops'], 1)
        other['chip_state']['tempstorage'].reverse()
        with self.assertRaises(ValueError):
            d.paired('p', base, other)

    def test_missing_pairs_and_invalid_times(self):
        a = np.array([(.25, 4), (.3, 5)], dtype=[('seconds', float), ('steps', int)])
        case = dict(name='p', sat=[0]*4, heuristic=[0]*5, heuristic_s=.01)
        rows = d.compare(case, a, np.random.RandomState(0))
        self.assertEqual(rows[0]['counted'], d.DRAWS)
        self.assertIsNone(d.summarize([rows[2]])['counted_only'])
        self.assertEqual(rows[3]['won'], d.DRAWS)
        a['seconds'][0] = np.nan
        with self.assertRaises(ValueError):
            d.compare(case, a, np.random.RandomState(0))

    def test_all_problems_and_exact_first_batch(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/'metrics.json'
            result = d.run(d.INPUT, out)
            with out.with_name('comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
        for counts in result['baseline_replay'].values():
            self.assertEqual([p for p,n in counts.items() if n == 100], ['1320'])
        self.assertEqual(len(rows), 400)
        for r in rows:
            self.assertEqual(int(r['won'])+int(r['tied'])+int(r['lost'])+int(r['missed']), 50)
        with np.load(d.INPUT, allow_pickle=False) as data:
            cases = json.loads(str(data['metadata']))['cases']
            fractions = []
            for c in cases:
                t = data[c['name']]['seconds']
                fractions.append(sum(x <= c['heuristic_s'] for x in t)/len(t))
        groups = result['groups']
        self.assertAlmostEqual(groups['matched']['exact_first_in_time_pct'], sum(fractions))
        self.assertEqual(fractions.count(0.), 60)
        self.assertEqual([groups[k]['missed'] for k in d.MODES], [0, 6, 3161, 0])
        self.assertAlmostEqual(groups['table']['counted_only']['mean_gap'], .7172)
        self.assertAlmostEqual(groups['matched']['counted_only']['heuristic'], 58.0929853181)
