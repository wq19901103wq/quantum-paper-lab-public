"""Synthetic bounds test software only, never original figure data."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import robust_lower as lower


class LowerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.reference = self.root/'fixture.csv'
        self.rows = [[n, f, .947, 1.003] for n in (3,4,5) for f in range(-22,50)]
        self.rows[0][2:] = ['', '']
        self.write()

    def write(self):
        with self.reference.open('w', newline='') as stream:
            w = csv.writer(stream)
            w.writerow(['scheme','MHz','low','high'])
            w.writerows(self.rows)

    def test_analytic_and_four_phase(self):
        self.assertAlmostEqual(lower.maximum_transfer(lower.propagate([.25,0],0)), 1)
        self.assertEqual(lower.maximum_transfer(lower.propagate([0,0],0)), 0)
        for f in (-22,0,49):
            u = lower.propagate([.1,.7,.3,-.5],f)
            values = []
            for beta in (0,math.pi/2,math.pi,3*math.pi/2):
                z = (complex(math.cos(beta/2),-math.sin(beta/2)),0,0,
                     complex(math.cos(beta/2),math.sin(beta/2)))
                values.append(abs(lower.mul(u,lower.mul(z,u))[2])**2)
            expected = sum(values)/4+math.hypot((values[0]-values[2])/2,
                                               (values[1]-values[3])/2)
            self.assertAlmostEqual(lower.maximum_transfer(u),expected,places=13)

    def test_real_archive_and_determinism(self):
        output = self.root/'out/metrics.json'
        m = lower.calculate(output,self.reference)
        before = output.read_bytes()
        csv_before = (output.parent/'comparison.csv').read_bytes()
        lower.calculate(output,self.reference)
        self.assertEqual(before,output.read_bytes())
        self.assertEqual(csv_before,(output.parent/'comparison.csv').read_bytes())
        self.assertFalse(m['paper_reproduced'])
        self.assertEqual(len(m['points']),216)
        self.assertEqual(m['summary']['3']['readable'],71)
        self.assertEqual(m['summary']['4']['readable'],72)
        self.assertLess(m['archive_cross_max_abs'],1e-12)
        for n in ('3','4','5'):
            self.assertAlmostEqual(m['summary'][n]['zero']['local'],
                {'3':.999482786,'4':.999343533,'5':.999999533}[n],places=8)

    def test_bad_reference(self):
        for mutation in ('missing','duplicate','halfblank','reversed','nan','range','scheme'):
            with self.subTest(mutation=mutation):
                original = [r[:] for r in self.rows]
                if mutation == 'missing': self.rows.pop()
                if mutation == 'duplicate': self.rows[-1] = self.rows[1][:]
                if mutation == 'halfblank': self.rows[1][2] = ''
                if mutation == 'reversed': self.rows[1][2:] = [1,.99]
                if mutation == 'nan': self.rows[1][2] = 'nan'
                if mutation == 'range': self.rows[1][3] = 1.004
                if mutation == 'scheme': self.rows[1][0] = 6
                self.write()
                with self.assertRaises(ValueError): lower.read_reference(self.reference)
                self.rows = original

    def test_bad_parameters_and_missing_input(self):
        for params in ([],[1],[float('nan'),0]):
            with self.assertRaises(ValueError): lower.propagate(params,0)
        result = subprocess.run([sys.executable,'-B',str(Path(lower.__file__)),
            '--output',str(self.root/'unused/metrics.json'),
            '--reference',str(self.root/'absent.csv')],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertFalse((self.root/'unused').exists())


if __name__ == '__main__':
    unittest.main()
