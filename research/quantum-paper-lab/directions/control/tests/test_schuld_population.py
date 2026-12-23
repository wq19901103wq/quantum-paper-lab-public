"""Check finite split counts against explicit, unrounded interference predictions."""
import csv
from itertools import combinations
import json
from math import comb, fsum
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import schuld_population as s
sys.path.pop(0)
ARCHIVE = ROOT/'results/schuld-population-20261223'


class PopulationTests(unittest.TestCase):
    def test_exhaustive(self):
        rng = np.random.default_rng(1703)
        for held in (2, 3, 4):
            for case in range(10):
                z = rng.normal(size=(12, 4))
                z /= np.linalg.norm(z, axis=1, keepdims=True)
                # Directly square the accepted branch for every training member.
                p = ((z[0]+z[1:])**2).sum(axis=1)/4
                a, b = p[:5], p[5:]
                if case == 0:
                    a = np.rint(a*s.SCALE)/s.SCALE
                    b = np.rint(b*s.SCALE)/s.SCALE
                for k, lo, hi, n in s.errors(a, b, held):
                    margins = [sum(x)-sum(y) for x in combinations(a, len(a)-k)
                               for y in combinations(b, len(b)-held+k)]
                    self.assertEqual(n, len(margins))
                    self.assertLessEqual(lo, sum(m < 0 for m in margins))
                    self.assertGreaterEqual(hi, sum(m <= 0 for m in margins))

    def test_ties_and_invalid_votes(self):
        # Both classes have equal total votes for every balanced selection.
        _, lo, hi, n = list(s.errors(np.ones(4), np.ones(4), 2))[1]
        self.assertEqual((lo, hi, n), (0, 16, 16))
        for x in (np.nan, -0.01, 1.01):
            with self.assertRaises(ValueError):
                s.counts(np.array([x]), 1)

    def test_totals_exceed_uint64(self):
        expected = comb(99, 19)
        self.assertGreater(expected, 2**64)
        hist = list(s.errors(np.zeros(49), np.ones(50)))
        self.assertEqual(sum(x[1] for x in hist), expected)
        self.assertEqual(sum(x[2] for x in hist), expected)

    def test_query_aggregation(self):
        stats = json.loads((ARCHIVE/'metrics.json').read_text())['tasks']
        with (ARCHIVE/'queries.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1200)
        for task, modes in stats.items():
            for mode, table in modes.items():
                for scheme in ('random', 'balanced'):
                    group = [r for r in rows if (r['task'], r['mode'], r['split']) == (task, mode, scheme)]
                    self.assertEqual(sorted(int(r['query']) for r in group), list(range(100)))
                    for j, col in enumerate(('lower_count', 'upper_count')):
                        mean = fsum(int(r[col])/int(r['selections']) for r in group)/100
                        self.assertAlmostEqual(mean, table[scheme]['error'][j], places=14)
                    self.assertLessEqual(table['any_split_p_acc_lower'], table[scheme]['p_acc'])

    def test_two_copy_acceptance(self):
        u = s.iris.encode(s.iris.iris(), np.arange(100), 'linear')
        gram = u @ u.T
        table = json.loads((ARCHIVE/'metrics.json').read_text())['tasks']['iris23']['copy_state']
        self.assertAlmostEqual(table['random']['p_acc'], (1+(gram[~np.eye(100,dtype=bool)]**2).mean())/2)
        self.assertGreater(table['any_split_p_acc_lower'], 0.505)
        for train, test in list(s.iris.splits(False))[:10]:
            v = s.iris.tensor(u)
            joint, _ = s.iris.probabilities(v, train, test)
            self.assertGreaterEqual(joint.sum(1).mean(), table['any_split_p_acc_lower'])
