import csv
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import parker_surfaces as ps


class OriginalMeshes(unittest.TestCase):
    def test_all_mesh_coordinates(self):
        with (ps.BASE/'points.csv').open() as f:
            points = list(csv.DictReader(f))
        for fig,m,n in ((1,28,3),(2,31,21),(4,11,11),(5,11,11)):
            rows = [r for r in points if int(r['fig'])==fig]
            self.assertEqual(len(rows),m*n)
            self.assertEqual({(int(r['i']),int(r['j'])) for r in rows},
                             {(i,j) for i in range(m) for j in range(n)})
            if fig>2:
                self.assertTrue(all(abs(float(r['plane_E'])-ps.initial(.3,1))<float(r['half_width'])
                                    for r in rows))

    def test_gaussian_trace_can_converge_before_entropy(self):
        _,stages = ps.gaussian(.3,.15)
        self.assertTrue(stages[0]['trace5'])
        self.assertLess(stages[0]['delta'],-.17)
        self.assertTrue(stages[-1]['entropy6'])

    def test_balanced_input_is_not_the_quoted_reference(self):
        E,trace = ps.cat_kernel(.5,1)
        self.assertAlmostEqual(E,ps.initial(.5,1),places=10)
        self.assertAlmostEqual(E,.94841846624,places=10)
        self.assertLess(abs(trace),1e-10)
        self.assertAlmostEqual(ps.initial(.3,1),.837251100735,places=10)

    def test_sharp_limit_preserves_the_sign_of_the_exponent(self):
        for a,b in ((0,0),(.3*math.pi,.6)):
            target = ps.eq47(a,b)
            np.testing.assert_allclose(ps.coefficient(a,b,0),target,atol=1e-12)
            E = ps.spectrum(ps.integral(a,b,0))
            self.assertAlmostEqual(E,ps.spectrum(target),places=11)
            self.assertGreater(abs(E-ps.spectrum(ps.coefficient(a,b,0,literal=True))),.01)

    def test_six_reversed_branches_survive_finer_quadrature(self):
        data = json.loads((ps.BASE/'metrics.json').read_text())
        self.assertFalse(data['paper_reproduced'])
        for f,matched in [('figure4',121),('figure5',11)]:
            self.assertEqual(data[f]['E']['matched'],matched)
            self.assertEqual(data[f]['omit_phase_h']['matched'],121)
        flipped = data['figure5']['reversals']
        self.assertEqual(len(flipped),6)
        for row in flipped:
            a,b = row['a_over_pi']*math.pi,row['b']
            E = ps.spectrum(ps.integral(a,b,.5))
            self.assertAlmostEqual(E,ps.spectrum(ps.coefficient(a,b,.5)),places=12)
            self.assertAlmostEqual(E-ps.initial(.3,1),row['refined_gain'],places=10)
            self.assertLess(row['refined_gain'],0)
            self.assertGreater(row['paper_gain'],0)
            self.assertGreater(ps.spectrum(ps.coefficient(a*1.28125,b,.5)),ps.initial(.3,1))

    def test_preprint_gain_uses_its_own_plane(self):
        data = json.loads((ps.BASE/'metrics.json').read_text())
        for f in (4,5):
            with (ps.BASE/f'fig{f}.csv').open() as src:
                rows = list(csv.DictReader(src))
            gains = [float(r['paper'])-float(r['plane']) for r in rows]
            summary = data[f'figure{f}']['paper']
            self.assertAlmostEqual(summary['gain'],max(gains),places=12)
            self.assertEqual(summary['wins'],sum(g>0 for g in gains))

    def test_gaussian_swap_unequal_widths(self):
        for mu in (0,.5):
            fit = ps.gaussian_swap(.5,.75,mu)
            self.assertLess(fit['gain'],0)
            for row in fit['cases']:
                self.assertLess(abs(row['delta']),1e-9)
