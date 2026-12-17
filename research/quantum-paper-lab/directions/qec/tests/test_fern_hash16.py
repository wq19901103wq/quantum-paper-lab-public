import itertools
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_hash16 as sim


def enumerate_two(probs, swap=False):
    """Sum 4^5 errors per block and the 16^2 ordered flag pairs explicitly."""
    alphabet=[(0,0),(1,0),(1,1),(0,1)]
    def encode(block, phase):
        if phase:
            block=[(z,x) for x,z in block]
        x0=block[0][0]
        z0=sum(z for x,z in block)%2
        return tuple(x^x0 for x,z in block[1:]), (z0,x0) if phase else (x0,z0)
    inner={}
    for word in itertools.product(range(4),repeat=5):
        s,k=encode([alphabet[i] for i in word],swap)
        group=inner.setdefault(s,{})
        group[k]=group.get(k,0.)+math.prod(probs[i] for i in word)
    terms=[]
    for a,b in itertools.product(inner.values(),repeat=2):
        outer={}
        for x,y in itertools.product(a,b):
            s,k=encode([x,y],not swap)
            group=outer.setdefault(s,{})
            group[k]=group.get(k,0.)+a[x]*b[y]
        for group in outer.values():
            w=sum(group.values())
            terms.append(w*sim.entropy([p/w for p in group.values()]))
    return math.fsum(terms)


class TestHash16(unittest.TestCase):
    def test_ordered_and_mirror(self):
        for y,gap in [(0.,0.),(.001,0.),(.0001,.001)]:
            p=sim.hashing(y,gap)
            pi,px,py,pz=p
            total=sum(sim.logical(p,2))
            self.assertAlmostEqual(total,enumerate_two(p),places=12)
            self.assertAlmostEqual(total,enumerate_two((pi,pz,py,px),True),places=12)

    def test_weights(self):
        for m in [1,2,3,16]:
            rows=sim.patterns(m)
            self.assertEqual(len(rows),math.comb(m+5,5))
            self.assertEqual(sum(w for counts,w in rows),6**m)

    def test_level_five(self):
        root=.1136035645
        def residual(p):
            return sum(sim.logical((1-2*p,p,0,p)))-1
        self.assertLess(residual(root-5e-11),0)
        self.assertGreater(residual(root+5e-11),0)

    def test_center_and_grid(self):
        r=sim.calculate()
        self.assertFalse(r['paper_reproduced'])
        self.assertEqual((r['compared'],r['at_most'],r['below_one']),(49,49,49))
        self.assertEqual(r['center'],r['max_logical'])
        self.assertTrue(r['center_rounds_to_bound'])
        self.assertAlmostEqual(r['center']['logical'],r['center_fourier'],delta=2e-12)
        for row in r['comparisons']:
            self.assertAlmostEqual(row['physical'],1.,places=13)
            self.assertAlmostEqual(row['px']-row['pz'],row['px_minus_pz'],places=14)
            self.assertEqual(row['at_most'],row['excess']<=0)

    def test_bracket(self):
        self.assertRaises(ValueError,sim.hashing,0.,-.01)
        self.assertRaises(ValueError,sim.hashing,.8,.3)
