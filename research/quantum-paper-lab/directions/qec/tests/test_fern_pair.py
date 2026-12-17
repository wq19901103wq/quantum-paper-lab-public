import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import fern_pair as pair
import fern_independent as ref


class TestPair(unittest.TestCase):
    def test_phase_weights(self):
        for z in (.095, .105, .173, .32, .49):
            h = pair.hz(z)
            for n in (1,2,5,8):
                q = (1-(1-2*z)**n)/2
                for m in (1,2,5,77,219):
                    self.assertAlmostEqual(h[n-1,m-1],ref.phase_flip_entropy(m,q),delta=1e-12)

    def test_bounded_moments(self):
        for x in (.01,.105,.113):
            lo, hi = pair.info(x)
            for n in (1,2,3,7,8):
                for m in (1,2,3):
                    val = ref.logical_parity_information(n,m,x)
                    self.assertLessEqual(lo[n-1,m-1]-1e-13,val)
                    self.assertLessEqual(val,hi[n-1,m-1]+1e-13)

    def test_diagonal_and_zoom(self):
        x = .11274584341976
        z,n,m = pair.optimum(x)
        self.assertAlmostEqual(x,z,delta=1e-11)
        self.assertEqual((n,m),(5,77))
        for a, expected in [(.0001,(1,219)),(.10727,(1,7)),(.108625,(5,87)),(.113,(7,219))]:
            self.assertEqual(pair.optimum(a)[1:],expected)

    def test_every_selected_root(self):
        metrics = json.loads((pair.HERE/'metrics.json').read_text())
        for r in metrics['comparisons']:
            n,m = r['n'],r['m']
            q = (1-(1-2*r['local'])**n)/2
            self.assertAlmostEqual(ref.phase_flip_entropy(m,q),
                                   ref.logical_parity_information(n,m,r['x']),delta=1e-10)
        self.assertEqual(len(metrics['comparisons']),242)
        self.assertEqual([g['passed'] for g in metrics['groups']],[18,17,100,100])
        self.assertFalse(metrics['paper_reproduced'])
        self.assertEqual([g['smooth_rounded'] for g in metrics['groups']],[20,20,91,92])
        self.assertEqual([g['smooth_within'] for g in metrics['groups']],[21,21,97,97])

    def test_anisotropic_display_scale(self):
        sx,sz = .03/5600,.03/4000
        self.assertTrue(pair.touches(.1+2370*sx,.1+1708*sz,sx,sz))
        self.assertFalse(pair.touches(.1+1693*sz,.1+2392*sx,sz,sx))
