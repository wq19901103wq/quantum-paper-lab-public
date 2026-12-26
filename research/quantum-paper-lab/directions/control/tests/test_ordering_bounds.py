from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import ordering_bounds as ob


class GaussianOrdering(unittest.TestCase):
    def test_switch_and_literal(self):
        self.assertAlmostEqual(ob.glems(3,1,3,True),8/3)
        self.assertAlmostEqual(ob.glems(3,1,3),2.25)
        self.assertEqual(ob.glems(3,0,2,True),0)
        self.assertGreater(ob.glems(3,0,2),1)
        for d in (-1,0,1):
            for g in (1+2*abs(d),ob.switch(3,d),3.4,4):
                cm = ob.old.cm_params(3,d,g,-1)
                self.assertAlmostEqual(ob.glems(3,d,g),ob.wolf_m(cm),places=10)
                self.assertAlmostEqual(ob.glems(3,d,g),ob.eq37(*cm,g),places=9)

    def test_strict_inversion(self):
        gm, gl = ob.gmems_cm(3,1,3.4),ob.old.cm_params(3,1,3.4,-1)
        self.assertLess(ob.pt(*gm),ob.pt(*gl))
        self.assertLess(ob.wolf_m(gm),ob.wolf_m(gl))
        self.assertGreater(ob.printed29(*gm),ob.printed29(*gl))
        grid = ob.old_grid()
        self.assertEqual((grid['equal'],grid['inverted'],sum(grid.values())),(2,89,3993))

    def test_generic_extrema(self):
        u = np.random.default_rng(782).random((64,4))
        cm = ob.sample(u)
        score, gap = ob.optimum(*cm)
        self.assertLess(gap,1e-12)
        for k, args in enumerate(zip(*cm)):
            self.assertAlmostEqual(ob.wolf_m(args),1+score[k]**2,places=9)
            self.assertAlmostEqual(ob.pt(*args),ob.old.wolf.pt_min_sympl(ob.old.cm_4x4(*args)),places=10)
        u[:,2] = 1
        np.testing.assert_allclose(ob.pt(*ob.sample(u)),1,atol=1e-10,rtol=0)

    def test_maximum_without_convexity(self):
        rows,_ = ob.fixed_pt()
        m = np.array([r['m_gl'] for r in rows]).reshape(-1,17)
        self.assertGreater(np.diff(m).min(),0)
        self.assertLess(np.diff(m,n=2).min(),-.015)
        self.assertLess(max(r['max_excess'] for r in rows),1e-10)
