import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from cpf_ensemble import band, feasible, mean_value, replay, compare_regions
from cpf_survival import solve, evaluate


class EnsembleTests(unittest.TestCase):
    def test_moment_replay(self):
        for mu,v in [(0,0),(1,1),(.5,.25),(.5,1/3),(.3,.3),(.7,.55)]:
            d = replay(mu,v)
            self.assertAlmostEqual(sum(w for p,w in d),1)
            self.assertTrue(all(0 <= p <= 1 and 0 <= w <= 1 for p,w in d))
            self.assertAlmostEqual(sum(p*w for p,w in d),mu)
            self.assertAlmostEqual(sum(p*p*w for p,w in d),v)

    def test_ratio_of_expectations(self):
        N,D = [1,0,0],[1,1,0]
        self.assertAlmostEqual(mean_value(N,D,.5,.5),2/3)
        self.assertNotAlmostEqual(mean_value(N,D,.5,.5),.5*(1+.5))
        with self.assertRaises(ValueError):
            mean_value(N,D,.5,.1)

    def test_empty_and_vertical(self):
        self.assertFalse(feasible([[-.4,1,0],[.3,-1,0]])['nonempty'])
        r = feasible([[-.5,1,0],[.5,-1,0]])
        self.assertTrue(r['nonempty'])
        self.assertAlmostEqual(r['witness'][0],.5)
        self.assertTrue(feasible([])['nonempty'])

    def test_parabola_tangent_singleton(self):
        # v <= mu-.25 touches v=mu^2 only at (.5,.25).
        r = feasible([[-.25,1,-1]])
        self.assertTrue(r['nonempty'])
        self.assertAlmostEqual(r['witness'][0],.5)
        self.assertAlmostEqual(r['witness'][1],.25)
        self.assertFalse(feasible([[-.250001,1,-1]])['nonempty'])

    def test_line_crossing_and_thin_cell(self):
        for gap in [0.,1e-8]:
            r = feasible([[-.4,1,0],[.4+gap,-1,0],[-.2,0,1],[.3,0,-1]])
            self.assertTrue(r['nonempty'])
            mu,v = r['witness']
            self.assertTrue(.4-1e-12 <= mu <= .4+gap+1e-12)
            self.assertTrue(.2-1e-12 <= v <= .3+1e-12)
        self.assertFalse(feasible([[-.5,0,1],[-.4,1,-1]])['nonempty'])

    def test_band_matches_direct_distribution(self):
        N,D = [.8,.1,.05],[.9,.08,0]
        mu,v = .5,1/3
        value = mean_value(N,D,mu,v)
        planes = band(N,D,value,1e-6)
        self.assertTrue(all(c+b*mu+a*v >= 0 for c,b,a in planes))
        d = replay(mu,v)
        n = sum(w*(N[0]+N[1]*p+N[2]*p*p) for p,w in d)
        den = sum(w*(D[0]+D[1]*p) for p,w in d)
        self.assertAlmostEqual(n/den,value)

    def test_physical_baseline_and_steps(self):
        f,c = solve(1,100),solve(1,100,h=.025)
        for metric in ('projection','trace'):
            self.assertAlmostEqual(mean_value(f[metric],f['survival'],.5,.25),
                                   evaluate(f[metric],f['survival'],.5),places=14)
            self.assertLess(sum(abs(x-y) for x,y in zip(f[metric],c[metric])),1e-6)
        self.assertAlmostEqual(mean_value(f['projection'],f['survival'],.5,.25),
                               .98787500,places=8)
        self.assertLess(f['residual'],1e-7)
        self.assertLess(f['final_energy'],1e-7)

    def test_convergence_guard(self):
        self.assertEqual(compare_regions(feasible([]),feasible([])),0)
        with self.assertRaises(ArithmeticError):
            compare_regions(feasible([]),feasible([[-1,0,0]]))


if __name__ == '__main__':
    unittest.main()
