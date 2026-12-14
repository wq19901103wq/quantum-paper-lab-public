"""Standard-library checks; all generated files confined to TMPDIR."""
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import tempfile
import unittest

P = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('w_separable',P/'scripts/w_separable.py')
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class BoundsTests(unittest.TestCase):
    def test_hadamard_complex_fourth_moments(self):
        rng = random.Random(39)
        m = w.wo.output_matrix(11,0)
        for _ in range(1000):
            a = [complex(rng.gauss(0,1),rng.gauss(0,1)) for _ in range(4)]
            n = math.sqrt(sum(abs(x)**2 for x in a))
            a = [x/n for x in a]
            weights = [abs(x)**2 for x in a]
            e2 = sum(weights[i]*weights[j] for i in range(4) for j in range(i))
            collision = sum(abs(sum(x*y for x,y in zip(row,a)))**4 for row in m)
            self.assertLessEqual(collision,.25+2*e2+1e-12)
            self.assertLessEqual(6*math.sqrt(math.prod(weights)),e2+1e-12)

    def test_product_identity_and_bound(self):
        rng = random.Random(90)
        m = w.wo.output_matrix(11,0)
        for _ in range(200):
            z = [complex(rng.random(),rng.random())*.3 for _ in range(4)]
            psi = w.wo.w.ket(z,[[i] for i in range(4)])
            p = abs(psi[0])**2
            q = sum(abs(psi[1<<i])**2 for i in range(4))
            r = sum(abs(x)**2 for i,x in enumerate(psi) if i.bit_count()>1)
            R = 8*p*r/(3*q*q)
            delta,_ = w.wo.w.observe([psi[1<<i]/math.sqrt(q) for i in range(4)],m,'eq30')
            self.assertGreaterEqual(delta+1e-12,w.separable_pure_bound(11,R))

    def test_simplex_vertices_and_triangle(self):
        self.assertAlmostEqual(w.purity_cap([0]*4,[1]*4),1)
        self.assertAlmostEqual(w.purity_cap([.25]*4,[.25]*4),.25,places=8)
        self.assertIsNone(w.simplex_box([.3]*4,[.4]*4))
        self.assertFalse(w.triangle_possible([1,0,0,0],[1,0,0,0],[.5]*4,.05))
        self.assertTrue(w.triangle_possible([.25]*4,[.25]*4,[.5]*4,.05))

    def test_mixture_bound_on_explicit_product_ensembles(self):
        rng = random.Random(943)
        m = w.wo.output_matrix(11,0)
        for _ in range(100):
            ps,qs,rs = 0.0,0.0,0.0
            clicks = [0.0]*4
            for _ in range(5):
                z = [complex(rng.random(),rng.random())*.5 for _ in range(4)]
                psi = w.wo.w.ket(z,[[i] for i in range(4)])
                p = abs(psi[0])**2
                q = sum(abs(psi[1<<i])**2 for i in range(4))
                r = sum(abs(x)**2 for i,x in enumerate(psi) if i.bit_count()>1)
                _,f = w.wo.w.observe([psi[1<<i]/math.sqrt(q) for i in range(4)],m,'eq30')
                ps,qs,rs = ps+p/5,qs+q/5,rs+r/5
                clicks = [x+q*y/5 for x,y in zip(clicks,f)]
            f = [x/qs for x in clicks]
            delta = 1-sum(x*x for x in f)
            self.assertGreaterEqual(delta+1e-12,w.separable_mixed_bound(11,8*ps*rs/(3*qs*qs)))

    def test_budget_is_global_and_improves(self):
        m = w.wo.output_matrix(11,0)
        lo,_,_ = w.triangle_bound(m,.2,50)
        hi,_,_ = w.triangle_bound(m,.2,1000)
        self.assertGreaterEqual(hi+1e-9,lo)
        self.assertLessEqual(hi,.103489+1e-6)
        for R in (-1,float('nan'),.8):
            with self.assertRaises(ValueError):
                w.triangle_bound(m,R)

    def test_output_contract(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            out = Path(tmp)/'metrics.json'
            result = w.run(out,nodes=20)
            self.assertFalse(result['paper_reproduced'])
            self.assertEqual(len(result['records']),25)
            self.assertEqual(sum(r['cut']=='separable' for r in result['records']),18)
            self.assertEqual(json.loads(out.read_text()),result)
            for name in ('metrics.json','comparison.csv'):
                data = (out.parent/name).read_bytes()
                self.assertNotIn(b'\r',data)
                self.assertNotIn(b'NaN',data)
            for r in result['records']:
                self.assertLessEqual(r['new_pure_lower'],r['new_upper']+1e-8)
                self.assertGreaterEqual(r['new_mixed_lower'],r['old_mixed_lower'])


if __name__=='__main__':
    unittest.main()
