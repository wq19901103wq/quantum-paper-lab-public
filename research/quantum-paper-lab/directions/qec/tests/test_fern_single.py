import itertools
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_single as s


def entropy(x, n):
    """Enumerate the actual strings, keeping a distinct key for each readout."""
    rows = {}
    for mask in itertools.product((0, 1), repeat=n):
        syndrome = tuple(t ^ mask[0] for t in mask[1:])
        rows.setdefault(syndrome, [0.,0.])[mask[0]] += x**sum(mask)*(1-x)**(n-sum(mask))
    return math.fsum(p*math.log2(sum(row)/p) for row in rows.values() for p in row)


class TestSingle(unittest.TestCase):
    def test_complement_pairs(self):
        for x in (.005, .1011, .23, .49):
            logs, zs = s.log_entropy(x), s.thresholds(x)
            for n in range(1, 11):
                h = entropy(x,n)
                self.assertAlmostEqual(math.exp(logs[n-1]),h,places=12)
                q = (1-(1-2*zs[n-1])**n)/2
                self.assertAlmostEqual(h+s.hashing.h(q),1.,places=12)

    def test_underflow_and_long_codes(self):
        for x in (.0001, .11210741, .25, .49):
            logs, zs = s.log_entropy(x), s.thresholds(x)
            self.assertTrue(s.np.isfinite(logs).all())
            self.assertTrue(s.np.all((0<zs)&(zs<.5)))
            self.assertEqual(len(zs),1500)
            for n in (51, 500, 1499, 1500):
                # Independent summation with binomial probabilities in log space.
                q = math.log((1-x)/x)
                masses = []
                for k in range(n+1):
                    a = (n-2*k)*q
                    term = math.log1p(math.exp(-abs(a)))+max(-a,0.)
                    if term:
                        masses.append(math.log(math.comb(n,k))+k*math.log(x)+(n-k)*math.log1p(-x)
                                      +math.log(term/s.LN2))
                peak = max(masses)
                self.assertAlmostEqual(peak+math.log(math.fsum(math.exp(t-peak) for t in masses)),
                                       logs[n-1],delta=1e-10)
        self.assertLess(s.log_entropy(.0001)[-1],-1000)
        self.assertEqual(s.optimum(.49)[1],1500)

    def test_hashing_and_symmetry(self):
        self.assertEqual(s.optimum(0.),(.5,None))
        self.assertEqual(s.optimum(.5),(0.,None))
        x = .11210741017382
        z, n = s.optimum(x)
        self.assertEqual(n,7)
        self.assertAlmostEqual(z,x,places=12)
        self.assertAlmostEqual(s.thresholds(x)[0],s.hashing.ordinate(x),places=12)
        switch = s.transition()
        self.assertEqual((switch['left'],switch['right']),(5,7))
        self.assertAlmostEqual(switch['x'],.11180967449,places=10)

    def test_steep_segment_and_zoom(self):
        out = json.loads((s.HERE/'metrics.json').read_text())
        rows = out['comparisons']
        self.assertGreater(abs(rows[0]['axis_difference_eps']),s.RADIUS)
        self.assertTrue(rows[0]['within'])
        self.assertEqual([g['passed'] for g in out['groups']],[100,100,0,0])
        self.assertEqual([g['smooth_rounded'] for g in out['groups']],[99,100,5,4])
        self.assertEqual([r['best_n'] for r in rows[-12:]],[5,5,5,7,7,7]*2)
        for r in rows[-12:]:
            self.assertFalse(r['within'])
            self.assertTrue(r['smooth_within'])
        self.assertFalse(out['paper_reproduced'])
