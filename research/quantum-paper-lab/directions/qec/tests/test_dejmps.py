"""Reproduce the published grid without the original PostScript files."""
import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/dejmps-20261214"
sys.path.insert(0, str(ROOT / "scripts"))
from dejmps import BELL, populations, purify, trajectory
from dejmps_compare import compare, paper, sensitivity


class PurificationTests(unittest.TestCase):
    def test_different_pairs_eq8(self):
        a, b, c, d = .63, .09, .12, .16
        A, B, C, D = .45, .22, .30, .03
        left = BELL.T @ np.diag([a, b, c, d]) @ BELL
        right = BELL.T @ np.diag([A, B, C, D]) @ BELL
        state, prob = purify(left, right)
        expected = [a*A + b*B, c*D + d*C, c*C + d*D, a*B + b*A]
        self.assertAlmostEqual(prob, (a+b)*(A+B) + (c+d)*(C+D), delta=1e-12)
        np.testing.assert_allclose(populations(state)*prob, expected, rtol=0, atol=1e-12)
        np.testing.assert_allclose(state, state.conj().T, rtol=0, atol=1e-12)
        self.assertGreaterEqual(np.linalg.eigvalsh(state).min(), -1e-12)

    def test_boundary_and_consumption(self):
        for i, (weights, _, fraction) in enumerate(trajectory(1., 10)):
            self.assertAlmostEqual(weights[0], 1., delta=1e-12)
            self.assertAlmostEqual(fraction, 2.**-i, delta=1e-12)
        for weights, _, _ in trajectory(.5, 10):
            self.assertAlmostEqual(weights[0], .5, delta=1e-12)
        for initial in (.55, .7, .95):
            _, p, y = list(trajectory(initial, 1))[1]
            self.assertAlmostEqual(p, ((2*initial+1)**2 + 4*(1-initial)**2)/9, delta=1e-12)
            self.assertAlmostEqual(y, p/2, delta=1e-12)

    def test_all_points_and_equations(self):
        paths = json.loads((OUT / "paper.json").read_text())
        surface, efficiency = paper(paths)
        self.assertEqual(set(surface), {(i, j) for i in range(11) for j in range(11)})
        np.testing.assert_allclose([e[2] * 147 for e in efficiency],
                                   [0, 5, 14, 27, 42, 57, 74, 91, 109, 128, 147], atol=1e-12)
        first, second, metrics = compare(surface, efficiency)
        self.assertTrue(metrics["matched"])
        self.assertEqual(metrics['formulas']['rounds'], 110)
        for name, data, tolerance, count in [('figure1', first, .015, 121),
                                             ('figure2', second, 1/147, 11)]:
            self.assertEqual(metrics[name]['matched'], count)
            self.assertLessEqual(metrics[name]['max_abs'], tolerance)
            with (OUT / (name + '.csv')).open() as f:
                saved = list(csv.DictReader(f))
            for row, record in zip(data, saved, strict=True):
                for k, v in row.items():
                    if v is not None:
                        self.assertAlmostEqual(v, float(record[k]), delta=1e-12)
        for j, row in enumerate(second):
            branch = first[j*11+1:(j+1)*11]
            self.assertAlmostEqual(row['simulation'], np.prod([r['acceptance'] for r in branch]),
                                   delta=1e-12)
            self.assertAlmostEqual(row['fraction'], row['simulation']/1024, delta=1e-12)

    def test_no_discarding_outliers(self):
        surface, efficiency = paper(json.loads((OUT / 'paper.json').read_text()))
        surface[0, 0] = (0, 0, .6)
        efficiency[-1] = (0, 0, .9)
        _, _, metrics = compare(surface, efficiency)
        self.assertFalse(metrics['matched'])
        self.assertEqual(metrics['figure1']['matched'], 120)
        self.assertEqual(metrics['figure2']['matched'], 10)

    def test_first_crossings(self):
        rows = sensitivity()
        self.assertEqual(len(rows), 20)
        for row in rows:
            for i, prefix in enumerate(('', 'bennett_')):
                end = row[prefix + 'round']
                tr = list(trajectory(row['initial'], end, bennett=bool(i)))
                self.assertEqual(row[prefix + 'fraction'], tr[-1][2])
                if row['rule'] == 'first_hit':
                    self.assertGreaterEqual(tr[-1][0][i], row['target'])
                    self.assertTrue(all(step[0][i] < row['target'] for step in tr[:-1]))
                else:
                    self.assertEqual(end, 10)
            self.assertEqual(row['ratio'], row['fraction'] / row['bennett_fraction'])


if __name__ == '__main__':
    unittest.main()
