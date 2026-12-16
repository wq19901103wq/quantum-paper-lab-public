import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import fern_hashing as fh


class Hashing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fh.calculate()
        cls.inputs = json.loads((fh.HERE/'vertices.json').read_text())

    def test_product_entropy(self):
        for x in (.0, .0001, .11, .25, .49, .5):
            z = fh.ordinate(x)
            probs = [(1-x)*(1-z), x*(1-z), x*z, (1-x)*z]
            self.assertAlmostEqual(sum(probs),1)
            self.assertAlmostEqual(-sum(p*math.log2(p) for p in probs if p),1,places=13)
            self.assertAlmostEqual(fh.ordinate(z),x,places=11)

    def test_disk_is_two_dimensional(self):
        x = .001
        step = 1.e-5
        self.assertGreater(abs(fh.ordinate(x)-fh.ordinate(x+2*step)),2.5*step)
        self.assertTrue(fh.touches(x,fh.ordinate(x+2*step),step,step))
        self.assertTrue(fh.touches(x,fh.ordinate(x-2*step),step,step))
        self.assertFalse(fh.touches(.12,.12,step,step))
        self.assertFalse(fh.touches(.09,.09,step,step))

    def test_figure_panels(self):
        self.assertFalse(self.data['paper_reproduced'])
        self.assertEqual(len(self.data['comparisons']),208)
        for v in ('v3','v2'):
            self.assertEqual(self.data['scores'][v+'_ind'],dict(total=100,passed=100))
            self.assertEqual(self.data['scores'][v+'_inds'],dict(total=4,passed=0))
            for r in self.data['comparisons']:
                if r['panel']=='inds':
                    self.assertIn(r['index'],range(1,5))
                    self.assertLess(r['delta_eps'],-5.)
        fine = [r for r in self.data['cross_version'] if r['panel']=='inds']
        self.assertTrue(all(r['entropy_interval'][0]>0 for r in fine))

    def test_intersection_of_corrections(self):
        self.assertIsNone(fh.overlap([1,2],[3,4]))
        self.assertEqual(fh.overlap([1,2],[2,4]),[2,2])
        for model, n in [('entropy',11),('offset',16),('scale',2)]:
            r = self.data['diagnostic_hypotheses'][model]
            self.assertEqual(r['held_out'],94)
            self.assertEqual(len(r['misses']),n)
            self.assertEqual(r['misses'][:2],[5,33])
            self.assertIsNone(r['common_range'])
            self.assertLess(0,r['fitted_range'][0])
            self.assertLess(r['fitted_range'][0],r['fitted_range'][1])

    def test_binomial_moments(self):
        for i in (0,1,19,26,76,98,99):
            w = fh.weights(i)
            self.assertAlmostEqual(math.fsum(p for j,p in w),1,places=14)
            mean = 5000*i/99
            self.assertAlmostEqual(math.fsum(j*p for j,p in w),mean,places=10)
            self.assertAlmostEqual(math.fsum((j-mean)**2*p for j,p in w),
                                   mean*(99-i)/99,places=9)

    def test_rendering_is_a_separate_diagnostic(self):
        self.assertTrue(self.data['rendering']['post_hoc'])
        for r in self.data['comparisons']:
            l,b,w,h = fh.FRAMES[r['version'],r['panel']]
            start,span = (0.,.5) if r['panel']=='ind' else (.1,.03)
            self.assertEqual(round(l+w*(r['bezier_qx']-start)/span),r['eps_x'])
            self.assertEqual(round(b+h*(r['bezier_qz']-start)/span),r['eps_z'])
        for v in ('v2','v3'):
            score = self.data['rendering']['scores'][v+'_inds']
            self.assertEqual(len(score['clipped_errors']),2)
            self.assertLess(score['max_abs_eps'],.5)
        for r in self.inputs:
            if r['panel']=='ind':
                self.assertEqual(r['bit_x'],[x for x,y in r['vertices']])

    def test_counterexample_survives_relocation(self):
        check = self.data['rendering']['sampling']
        self.assertTrue(all(not r['outer_misses'] for r in check['axes'].values()))
        misses = {k:v['smooth_misses_eps'] for k,v in check['axes'].items() if v['smooth_misses_eps']}
        self.assertEqual(list(misses),['v2_phase_z'])
        self.assertAlmostEqual(misses['v2_phase_z']['27'],-.61326999,places=7)
        self.assertIsNone(check['common_k'])
        self.assertEqual([v['allowed_k'] for v in check['transition']],
                         [[1279,4999],[1299,1317],[1313,1322],[1327,1341],[1,1378]])

    def test_eps_extraction(self):
        eps = (b'/gnulinewidth 5.000 def\n(Hashing bound)\nLT0\n0 0 M\n5 0 V\n'
               b'2 4 M\n1 -1 V\n4 5 L\nstroke\n')
        self.assertEqual(fh.extract(eps),[[2,4],[3,3],[4,5]])
        with self.assertRaises(ValueError):
            fh.extract(eps.replace(b'5.000',b'2.000'))


if __name__ == '__main__':
    unittest.main()
