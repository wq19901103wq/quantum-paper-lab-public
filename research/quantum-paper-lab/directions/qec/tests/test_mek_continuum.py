"""Exact rational checks independent of the interval polynomial evaluator."""
import csv
import io
import json
import os
from pathlib import Path
from fractions import Fraction as F
from decimal import localcontext
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import mek_continuum as m


def exact(s,p):
    c = p*0+1
    for letter in s:
        if letter == 'A':
            # Accepted and wrong pattern weight counts, in Bernstein form.
            acc = sum(n*p**k*(1-p)**(10-k) for k,n in
                      enumerate((1,0,13,32,50,64,50,32,13,0,1)))
            bad = sum(n*p**k*(1-p)**(10-k) for k,n in
                      enumerate((0,0,9,16,20,32,30,16,4,0,1)))
            factor = 5
        else:
            z = 1-2*p
            acc = (1+15*z**8)/16
            bad = (1-15*z**7+15*z**8-z**15)/32
            factor = 15
        p = bad/acc
        c *= factor/acc
    return p,c


class ContinuumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.metrics = m.run()

    def test_partition_and_exact_independent_checks(self):
        rows = self.rows
        self.assertTrue(self.metrics['full_coverage'])
        self.assertEqual(self.metrics['unresolved'], [])
        self.assertEqual(len(rows), 84)
        self.assertEqual(self.metrics['sequences'], ['AAB','AB'])
        self.assertEqual(rows[0]['lower'],self.metrics['domain'][0])
        self.assertEqual(rows[-1]['upper'],self.metrics['domain'][1])
        for a,b in zip(rows,rows[1:]):
            self.assertEqual(a['upper'],b['lower'])
        for row in rows:
            lo,hi = F(row['lower']),F(row['upper'])
            self.assertLess(lo,hi)
            self.assertEqual(row['status'], 'covered')
            self.assertNotIn(row['sequence'],m.old.MENU)
            # Reproduce every box certificate, including all reference comparisons.
            self.assertEqual(row,m.certify(m.D(row['lower']),m.D(row['upper']),row['sequence']))
            for p in (lo,(lo+hi)/2,hi):
                e,c = exact(row['sequence'],p)
                self.assertLessEqual(F(row['target_lower']),e)
                self.assertLessEqual(e,F(row['target_upper']))
                self.assertLessEqual(F(row['cost_lower']),c)
                self.assertLessEqual(c,F(row['cost_upper']))
                # Independent closed formulas at 450 digits avoid huge rational
                # denominators for the four-round reference paths.
                with localcontext() as ctx:
                    ctx.prec = 450
                    pd = m.D(p.numerator)/m.D(p.denominator)
                    refs = [exact(s,pd) for s in m.old.MENU]
                    ed,cd = exact(row['sequence'],pd)
                feasible = [k for q,k in refs if q <= ed]
                self.assertTrue(feasible)
                self.assertLess(cd,min(feasible))
                self.assertGreaterEqual(e,F('1e-30'))
                self.assertLessEqual(e,1)

    def test_reported_example(self):
        example = self.metrics['example']
        self.assertEqual(example['reference'], 'BA')
        target, c = exact('AB', F(1,100))
        err, ref = exact('BA', F(1,100))
        self.assertLess(err, target)
        self.assertLess(c, ref)
        self.assertLess(abs(c-ref-F(example['cost_difference'])), F(1,10**90))

    def test_tiny_probability_and_rounding(self):
        for s in ('A','B','AB','AAB'):
            for p in (F(1,10**50),F(1,100),F(3,100)):
                e,c = exact(s,p)
                q,k = m.evaluate(s,m.I(m.D(p.numerator)/m.D(p.denominator)))
                self.assertLessEqual(F(q.lo),e)
                self.assertLessEqual(e,F(q.hi))
                self.assertLessEqual(F(k.lo),c)
                self.assertLessEqual(c,F(k.hi))
        self.assertIsNone(m.certify(m.D('.01'),m.D('.011'),'BA'))

    def test_output_deterministic_rectangular_lf(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            outputs = []
            for name in ('first','second'):
                path = Path(tmp)/name/'metrics.json'
                subprocess.run([sys.executable,'-B','scripts/mek_continuum.py',
                                '--output',str(path)],check=True)
                metrics = path.read_bytes()
                table = path.with_name('comparison.csv').read_bytes()
                self.assertNotIn(b'\r',table)
                cells = list(csv.reader(io.StringIO(table.decode())))
                self.assertTrue(all(len(r)==len(m.FIELDS) for r in cells))
                self.assertEqual(json.loads(metrics),self.metrics)
                outputs.append((metrics,table))
            self.assertEqual(*outputs)


if __name__ == '__main__':
    unittest.main()
