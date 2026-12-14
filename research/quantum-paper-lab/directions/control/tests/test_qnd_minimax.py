"""Independent certificate checks on the complete archived curve."""
import csv
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from fractions import Fraction as F

SPEC = importlib.util.spec_from_file_location('qnd_minimax', Path(__file__).resolve().parents[1]/'scripts/qnd_minimax.py')
q = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(q)


class MinimaxTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.points = q.load_points()
        cls.metrics,cls.rows = q.solve(cls.points)

    def test_exact_global_certificate(self):
        c = self.metrics['certificate']
        u = tuple(map(F,c['normalized_covariance']))
        v = tuple(map(F,c['physical_covariance']))
        m = tuple(map(F,c['moment']))
        weights = list(map(F,c['weights']))
        self.assertEqual(sum(weights),1)
        self.assertTrue(all(w>0 for w in weights))
        # Reconstruct the weighted moment from original decimal data.
        accum = [F(0)]*3
        lower,upper = map(F,self.metrics['exact_bounds'])
        for i,(x,y) in enumerate(self.points):
            k = 2/(x*x*(1+x*x))
            r = 2*k*(x*y)**2
            self.assertLessEqual(q.quad(u,k),r)
            self.assertGreaterEqual(q.quad(v,k)/r,(1-upper)**2)
            self.assertLessEqual(q.quad(v,k)/r,(1+upper)**2)
            if i in c['support_indices']:
                w = weights[c['support_indices'].index(i)]
                for j,t in enumerate((k*k,-k,F(1))):
                    accum[j] += w*t/r
                self.assertEqual(q.quad(u,k),r)
        self.assertEqual(tuple(accum),m)
        self.assertEqual(m[0]*u[0]+2*m[1]*u[1]+m[2]*u[2],1)
        self.assertEqual(4*q.det(m)*q.det(u),1)
        self.assertGreater(u[0],0)
        self.assertGreaterEqual(q.det(v),1)
        self.assertLessEqual((1+lower)**4,4*q.det(m))
        self.assertLess(upper-lower,F(1,10**20))
        self.assertGreater(lower,F(13,100))

    def test_all_points_and_negative_result(self):
        self.assertEqual(len(self.rows),101)
        self.assertFalse(self.metrics['paper_reproduced'])
        self.assertEqual(self.metrics['passed_3pct'],0)
        self.assertAlmostEqual(self.metrics['upper_bound'],0.13495738588548453,places=14)
        self.assertGreater(min(r['relative_deviation'] for r in self.rows),0)

    def test_cli_determinism(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            output = Path(tmp)/'metrics.json'
            q.main(['--output',str(output)])
            first = output.read_bytes(),(output.parent/'comparison.csv').read_bytes()
            q.main(['--output',str(output)])
            self.assertEqual(first,(output.read_bytes(),(output.parent/'comparison.csv').read_bytes()))
            self.assertEqual(json.loads(first[0])['point_count'],101)
            with open(output.parent/'comparison.csv',newline='') as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),101)


if __name__=='__main__':
    unittest.main()
