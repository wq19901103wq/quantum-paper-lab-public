import itertools
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_high as f


def enumerate_physical(col,p):
    """Enumerate every 5-site Pauli error independently of flags()."""
    out = [[[0.,0.] for z in range(2)] for d in range(3)]
    noise = f.fw.channel_probs(col,p)
    for word in itertools.product(range(4),repeat=5):
        flip = sum(x in (1,2) for x in word)
        z = sum(x in (2,3) for x in word)%2
        out[min(flip,5-flip)][z][int(flip>2)] += math.prod(noise[x] for x in word)
    return [a for d in out for a in d]


def direct(cats,i,j,flip):
    """Condition two 5-site blocks on one outer syndrome and actual X parity."""
    row = [0.]*4
    for t,x,y in itertools.product(range(2),repeat=3):
        row[((0,3),(1,2))[x^y^flip][t]] += cats[i^t][x]*cats[j^t][y]
    actual = sum(cats[i][x]*cats[j][x^flip] for x in range(2))
    return actual,[w/sum(row) for w in row]


class HighLevelTests(unittest.TestCase):
    def test_distance_classes(self):
        for col in range(3):
            p = f.anchor(col)
            expected = enumerate_physical(col,p)
            for (q,b),(a,c) in zip(f.categories(col,p),expected,strict=True):
                self.assertAlmostEqual(q*(1+b)/2,a,places=13)
                self.assertAlmostEqual(q*(1-b)/2,c,places=13)

    @unittest.skipUnless(shutil.which('c++'),'needs C++17')
    def test_64_block_kernel_reduced_to_two_blocks(self):
        with tempfile.TemporaryDirectory() as td:
            exe = Path(td)/'high'
            f.build(exe)
            for col in range(3):
                p = f.anchor(col)
                cases = list(itertools.product(range(6),range(6),[0,1]))
                data = [' '.join(map(str,[0. if flip else .9999999]+
                        [int(k==i)+int(k==j) for k in range(6)])) for i,j,flip in cases]
                raw = subprocess.check_output([exe,'--leaf'],input=f.params(col)+'\n'.join(data)+'\n',
                                              text=True).splitlines()
                self.assertEqual(len(raw),5*len(cases))
                for g,x in enumerate(f.GRID):
                    base = enumerate_physical(col,p)
                    moved = enumerate_physical(col,p+x*f.STEP)
                    mass = 0.
                    for k,case in enumerate(cases):
                        w,*r = map(float,raw[k*5+g].split())
                        q,_ = direct(base,*case)
                        if q==0:
                            continue
                        actual,ref = direct(moved,*case)
                        self.assertAlmostEqual(w*q,actual,places=13)
                        mass += w*q
                        for a,b in zip(r,ref,strict=True):
                            self.assertAlmostEqual(a,b,places=13)
                    self.assertAlmostEqual(mass,1.,places=12)
                trial = f.draw(exe,col,778+col,7)
                self.assertEqual([r[0] for r in trial],[875,175,35,7])
                for r in trial:
                    self.assertEqual(r[0],r[8])
                    self.assertEqual(r[0],r[13])

    def test_correlated_interpolation(self):
        for x in (-.75,.15,.63):
            values = [(j-x)*(2+.1*j**2) for j in f.GRID]
            self.assertAlmostEqual(f.fit(values),x,places=13)
            self.assertGreater(abs(f.fit(values,short=True)-x),1e-6)
        with self.assertRaises(ValueError):
            f.fit([1]*5)
        # Exactly linear, with a known unbiased variance of the intercept.
        ys = [[j+e for j in f.GRID] for e in [-.5,0,.5]]
        row = [3]+list(map(sum,zip(*ys)))+[3]*10
        row += [sum(y[i]*y[j] for y in ys) for i in range(5) for j in range(i+1)]
        r = f.estimate(row)
        self.assertAlmostEqual(r['se_pp'],.01*math.sqrt(.25/3),places=12)
        self.assertAlmostEqual(r['offset_pp'],0.,places=13)

    def test_printed_precision(self):
        for s,expected in [('6.373(5)',.005),('11.395(1)',.001),('11.27(7)',.07)]:
            self.assertAlmostEqual(f.compare(s,0,0)['paper_se_pp'],expected)
        self.assertIsNone(f.compare('6.376',0,0)['paper_se_pp'])
        with self.assertRaises(ValueError):
            f.calculate([])


    def test_finished_archive(self):
        items = json.loads((f.HERE/'batches.json').read_text())
        result = f.calculate(items)
        self.assertEqual(result,json.loads((f.HERE/'metrics.json').read_text()))
        self.assertEqual(len(result['comparisons']),9)
        self.assertFalse(result['paper_reproduced'])
        for r in result['comparisons']:
            self.assertEqual(r['samples'],4194304*5**(10-r['level']))
            self.assertGreater(r['min_ess_fraction'],.9)
            self.assertGreater(r['jackknife_se_pp'],0.)
            self.assertEqual(r['mean_weight'][2],1.)
        with self.assertRaises(ValueError):
            f.calculate([items[1]]+items[1:])
        with self.assertRaises(ValueError):
            f.verify(dict(items[0],digest='mismatch'),0,0)
        items[0]['rows'][3][0] -= 1
        with self.assertRaises(ValueError):
            f.verify(items[0],0,0)


if __name__=='__main__':
    unittest.main()
