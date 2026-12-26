import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import mot_timing as timing


class TimingTests(unittest.TestCase):
    def test_endpoints_ignore_controls(self):
        path = 'M 0 1 L 2 3 C 4 5 6 7 8 9'
        self.assertEqual(list(timing.endpoints(path)), [[0,1],[2,3],[8,9]])

    def test_counts_and_last_duplicate(self):
        points = np.loadtxt(timing.OUT/'endpoints.csv', delimiter=',', skiprows=1)
        self.assertEqual(len(points), 4226)
        for rate in timing.RATES:
            t = points[points[:,0] == rate, 2]
            index = np.rint((t-1200)/210)
            self.assertLess(max(abs(t-1200-210*index)), 2*timing.UNIT)
            self.assertEqual(len(np.unique(index)), len(index)-1)
            self.assertEqual(index[-1],index[-2])
        self.assertEqual(timing.INITIAL[-1], 29970)

    def test_drift_rule_and_exceptions(self):
        grid = timing.ROOT/'mot-fig5a-20261211/drift-and-paper-curves.csv'
        bad = []
        with grid.open() as f:
            for row in csv.DictReader(f):
                ep = int(row['episode'])
                rate = float(row['rate_Gamma_per_10000'])
                mhz = {1.6:10, .82:5, .33:2, 0.:0}[abs(rate)]
                pred = np.sign(rate)*min(30., max(ep-30000,0)*mhz/10000)/6.063
                if abs(pred - float(row['paper_drift_approx_Gamma'])) > .01:
                    bad.append((rate,ep))
        self.assertEqual(bad, [(.82,90000),(-.82,90000)])

    def test_common_shape_windows(self):
        rows = timing.initial_shapes(np.loadtxt(timing.OUT/'initial.csv', delimiter=',', skiprows=1))
        self.assertEqual(len(rows), 21)
        self.assertEqual({r[2] for r in rows}, {107})
        by_method = json.loads((timing.OUT/'metrics.json').read_text())['mean_rmse']
        for label, value in by_method.items():
            self.assertAlmostEqual(value, np.mean([r[-1] for r in rows if r[1] == label]))
        for j in range(0, 21, 3):
            self.assertLess(rows[j+1][-1], min(rows[j][-1], rows[j+2][-1]))


if __name__ == '__main__':
    unittest.main()
