"""Independent algebra, archived baselines and real CLI output."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import zhang_loss as z


class LossTests(unittest.TestCase):
    def test_gain_equations(self):
        for e in (.019, .021):
            for p, loss in ((20., .012), (90., .016), (130., .020)):
                threshold = (.1+loss)**2/(4*e)
                g = (1-math.sqrt(p*.001/threshold))**-2
                self.assertAlmostEqual(z.loss_from_gain(p, g, e), loss, places=13)

    def test_two_branch_elimination(self):
        for p, loss in ((7., .012), (60., .026), (130., .035)):
            for b in (.14, z.B):
                s, a = z.spectrum(p, loss, .019, b)
                got, eta = z.pair_loss(10*math.log10(s), 10*math.log10(a))
                self.assertAlmostEqual(got, loss, places=13)
                self.assertAlmostEqual(eta, z.C*.1/(.1+loss), places=13)

    def test_rectangle_bounds(self):
        lo, hi = z.loss_interval(-4.6, 8.8, z.tolerance(10))
        for i in range(11):
            for j in range(11):
                l, _ = z.pair_loss(-4.6+(i/5-1)*z.tolerance(10),
                                   8.8+(j/5-1)*z.tolerance(10))
                self.assertGreaterEqual(l+1e-14, lo)
                self.assertLessEqual(l-1e-14, hi)

    def test_missing_and_threshold(self):
        with self.assertRaises(ValueError):
            z.interp([(15, .01), (20, .02)], 7)
        with self.assertRaises(ValueError):
            z.spectrum(1000, .01, .019)
        self.assertEqual(z.spectrum(0, .01, .019), (1., 1.))

    def test_archive_and_no_figure19_feedback(self):
        data = z.load()
        m, rows = z.run(data)
        self.assertFalse(m['paper_reproduced'])
        for e, count in (('0.019', 15), ('0.021', 4)):
            self.assertEqual(m['comparisons']['8/gain_baseline/'+e]['within'], count)
        self.assertEqual(m['comparisons']['19/square_offline/Victor/0.972']['within'], 7)
        changed = dict(data)
        changed[19, 'triangle'] = [(p, y+.05) for p, y in data[19, 'triangle']]
        _, other = z.run(changed)
        self.assertEqual([r['calculated'] for r in rows], [r['calculated'] for r in other])
        forward = [r for r in rows if r['series'] == 'triangle']
        self.assertEqual(sum(r['calculated'] is None for r in forward), 32)
        self.assertTrue(all(r['within'] is None for r in rows if r['series'] == 'gain_clipped'))

    def test_cli(self):
        # Temporary directory stays under the permitted checkout and is removed.
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
            out = Path(tmp)/'metrics.json'
            result = subprocess.run([sys.executable, '-B', str(SCRIPTS/'zhang_loss.py'),
                                     '--output', str(out)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            m = json.loads(out.read_text())
            with out.with_name('comparison.csv').open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), sum(v['count'] for v in m['comparisons'].values()))
            self.assertTrue({'paper', 'calculated', 'delta', 'condition', 'status'} <= rows[0].keys())
            self.assertTrue(all(r['calculated'] == '' for r in rows if r['status'] == 'outside archived gain support'))


if __name__ == '__main__':
    unittest.main()
