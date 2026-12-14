"""Check the polynomial bound independently and compare historical targets."""
import csv
from decimal import Decimal as D, localcontext
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dejmps_stopping as ds


class StoppingTest(unittest.TestCase):
    def test_packed_polynomials(self):
        for rounds in (1, 2, 4):
            num, den = ds.coefficients(rounds)
            self.assertEqual(len(num), 2**(rounds+1)-1)
            if rounds == 1:
                self.assertEqual(num, den)
            for t in (0, 1, 2):
                initial = Fraction(3+6*t, 6+6*t)
                yields = [list(ds.trajectory(initial, mode, rounds))[-1][2]
                          for mode in (True, False)]
                def evaluate(poly):
                    return sum(x*t**k for k, x in enumerate(poly))
                self.assertEqual(Fraction(evaluate(num), evaluate(den)), yields[0]/yields[1])

    def test_fixed_grid_and_ceiling(self):
        fixed = ds.compare_fixed()
        self.assertLess(fixed['max_abs_diff'], 1e-12)
        self.assertEqual(fixed['degree'], 2046)
        self.assertEqual(fixed['upper_rounded_up'], '3.273340')
        self.assertLess(max(fixed['ratios'].values()), float(fixed['upper_rounded_up']))
        self.assertEqual(fixed['ratios']['1.0'], 1)

    def test_cover_and_first_hit(self):
        with localcontext() as ctx:
            ctx.prec = 50
            for start in ds.STARTS:
                a = D(start)/1000
                rows = list(ds.intervals(a))
                high = 1-a
                paths = [list(ds.trajectory(a, True, 10)),
                         list(ds.trajectory(a, False, rows[-1]['bennett_rounds']))]
                for row in rows:
                    self.assertEqual(row['error_hi'], high)
                    low = row['error_lo']
                    self.assertLess(low, high)
                    for path, key in zip(paths, ('deutsch_rounds', 'bennett_rounds')):
                        i = row[key]-1
                        self.assertLessEqual(path[i][0], low)
                        self.assertTrue(all(e >= high for e, _, _ in path[:i]))
                    high = low
                self.assertEqual(high, min(e for e, _, _ in paths[0]))
            self.assertGreater(high, 0)
            self.assertEqual(1-high, 1)

    def test_previous_targets(self):
        with ds.REFERENCE.with_name('sensitivity.csv').open() as f:
            previous = list(csv.DictReader(f))
        checked = 0
        for r in previous:
            if r['rule'] != 'first_hit' or int(r['round']) > 10:
                continue
            target = 1-D(r['target'])
            hits = [x for x in ds.intervals(D(r['initial']))
                    if x['error_lo'] <= target < x['error_hi']]
            self.assertEqual(len(hits), 1)
            self.assertEqual((hits[0]['deutsch_rounds'], hits[0]['bennett_rounds']),
                             (int(r['round']), int(r['bennett_round'])))
            self.assertAlmostEqual(float(hits[0]['ratio']/D(r['ratio'])), 1., places=10)
            checked += 1
        self.assertGreater(checked, 0)

    def test_precision(self):
        rows = ds.partition(50)
        self.assertEqual(rows, ds.partition(90))
        self.assertEqual(len(rows), 1623)
        self.assertEqual(sum(x['near_1000'] for x in rows), 7)


if __name__ == '__main__':
    unittest.main()
