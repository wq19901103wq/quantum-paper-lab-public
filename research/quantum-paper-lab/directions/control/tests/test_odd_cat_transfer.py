import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import odd_cat_transfer as t


class OddCat(unittest.TestCase):
    def test_zero_reflection_and_success(self):
        r, q = t.R, t.Q
        c, prob = t.resource([0, r],1)
        self.assertEqual(prob[0],0)
        self.assertGreater(t.old.resource_coeffs(q,1,1,0,0,40)[-1],1)
        u = (q*(1-r*r))**2
        exact = (1-q*q)*(q*r*r)**2*(1+u)/(1-u)**3
        self.assertAlmostEqual(prob[1],exact,places=14)
        np.testing.assert_allclose((c*c).sum(axis=1),1,atol=1e-14,rtol=0)

    def test_conditional_overlap(self):
        for sub in (False, True):
            lam = t.Q*(1-t.R**2) if sub else t.Q
            for beta in (0j, .1+.2j, -.9+.7j):
                f, p = t.conditional(beta, lam, sub)
                _, direct, literal = t.fixed_output(lam, sub, beta, n=40)
                self.assertAlmostEqual(f,direct,places=10)
                self.assertGreater(p,0)
                self.assertGreater(f-literal,.2)
            self.assertAlmostEqual(t.cv.integrate(lam,1,t.ALPHA,sub,t.ALPHA,-1,80),
                                   t.cv.characteristic(lam,t.ALPHA,-1,sub),places=11)

    def test_input_parity_and_marginal(self):
        w, margin = t.fourier(None,False)
        self.assertAlmostEqual(w([0],[0])[0,0], -1/np.pi,places=12)
        cat = t.old.cat_amplitudes(t.ALPHA)
        x = np.linspace(-3,3,31)
        exact = t.old.marginal_x(np.outer(cat,cat.conj()),x)
        np.testing.assert_allclose(margin(x),exact,rtol=0,atol=1e-11)

    def test_figure_and_text_are_separate(self):
        with (t.BASE/'cutoffs.csv').open() as f:
            hits = [(r['arm'],r['levels']) for r in csv.DictReader(f) if int(r['passed'])==625]
        self.assertEqual(hits,[('twb','36'),('sub','36')])
        m = json.loads((t.BASE/'metrics.json').read_text())
        self.assertGreater(m['twb']['fringes']['eps_half_width_interval'][0],.2665)
        self.assertGreater(m['twb']['grid36_fidelity']-.6463,.002)
        for a in ('twb','sub'):
            self.assertLess(m[a]['convergence'],1e-9)
            for k in ('5','6'):
                self.assertEqual(m['comparisons'][k+'_'+a+'_swapped36']['passed'],625)
