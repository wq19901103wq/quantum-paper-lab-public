import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import alpha_readout as model
import alpha_prior
import gzip
from alpha_readout_inputs import interpolate


class ReadoutTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results, cls.rows = model.simulate()

    def test_distribution(self):
        self.assertAlmostEqual(model.gaussian(0), math.sqrt(10/math.pi))
        for s in range(3):
            xs = [i/100 for i in range(-200, 401)]
            pdf = [model.analytic(x, s) for x in xs]
            self.assertAlmostEqual(sum(pdf)/100, 1., places=10)
            self.assertAlmostEqual(sum(x*p for x, p in zip(xs, pdf))/100,
                                   self.results['samples'][s]['expected_mean'], places=10)
        self.assertLess(self.results['max_integral_error'], 1e-10)

    def test_monte_carlo(self):
        for sample in self.results['samples']:
            self.assertEqual(sum(sample['counts']), model.SHOTS)
            self.assertLess(abs(sample['mean_error']), .003)

    def test_condition_on_not_leaked(self):
        p, conditional = model.posterior(2.)
        self.assertAlmostEqual(sum(p), 1.)
        self.assertAlmostEqual(conditional, p[1]/(p[0]+p[1]))
        self.assertGreater(conditional, .99)
        self.assertLess(p[1], .01)

    def test_keep_caption_disagreement(self):
        curves = self.results['curves']
        self.assertEqual([curves[f'log10_density_{s}']['passed'] for s in range(3)], [60, 61, 62])
        self.assertEqual([curves[f'posterior_{s}']['passed'] for s in range(3)], [345, 248, 240])
        self.assertFalse(self.results['all_curves_match'])
        self.assertFalse(self.results['paper_reproduced'])
        d = self.results['diagnostic']
        self.assertAlmostEqual(d['median_prior'], .001, places=6)
        self.assertEqual((d['interior'], d['other_passed'], d['n']), (38, 921, 1035))

    def test_digitization(self):
        self.assertEqual(interpolate([(0, 2), (2, 6)], 1), 4)
        with self.assertRaises(ValueError):
            interpolate([(0, 2), (2, 6)], 3)
        with self.assertRaises(ValueError):
            model.density(0., 1, 3)

    def test_paired_observations(self):
        for p in (.1, .55, .9):
            z = alpha_prior.recover(p)
            self.assertAlmostEqual(model.posterior(z)[1], p, places=10)
        with self.assertRaises(ValueError):
            alpha_prior.recover(1.)
        with gzip.open(alpha_prior.INPUT, 'rb') as src:
            records = alpha_prior.analyze(src)
        self.assertEqual([r['n'] for r in records], [33326, 8363, 16707])
        for r in records:
            self.assertEqual(r['invalid_post2'], 0)
            self.assertAlmostEqual(r['median_prior'], .001348, places=6)
            for key in ('0.001', '0.005'):
                self.assertEqual(r['candidates'][key]['within_1pct'], 0)
        for r in records[1:]:
            fixed = r['candidates'][str(records[0]['median_prior'])]
            self.assertEqual(fixed['within_1pct'], r['n'])
