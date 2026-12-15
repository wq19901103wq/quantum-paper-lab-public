"""Offline allocation regression, derivative and budget boundary tests."""
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'scripts/sivak_allocation.py'
spec = importlib.util.spec_from_file_location('allocation', SCRIPT)
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)


class AllocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = a.analyze()

    def test_reconstruction_and_paper(self):
        self.assertEqual(self.result['independent_counts'], 226)
        self.assertEqual(self.result['current_budget'], 4378853376)
        self.assertEqual(self.result['centres'], list(range(220,331,10)))
        targets = [(-2.6394800437,-5.5355276664),(-2.7271274772,-3.9888709291)]
        for row, (local, paper) in zip(self.result['comparisons'], targets):
            self.assertAlmostEqual(row['local_change_pct'],local,places=7)
            self.assertAlmostEqual(row['paper_change_pct'],paper,places=7)
        for d in self.result['diagnostics'].values():
            self.assertLess(d['archive_max_abs_error'],1e-8)
            self.assertLess(d['derivative_max_relative_error'],1e-4)

    def test_budgets_constraints_and_variance(self):
        for diag in self.result['diagnostics'].values():
            plans = diag['allocations']
            current = plans['current']
            for name, plan in plans.items():
                rows = plan['counts']
                self.assertEqual(sum(r['shots'] for r in rows),plan['budget'])
                self.assertTrue(all(isinstance(r['shots'],int) and r['shots']>0 for r in rows))
                self.assertAlmostEqual(plan['se_pp']**2,sum(r['variance_pp2'] for r in rows),places=10)
                self.assertAlmostEqual(sum(plan['variance_by_source_pp2'].values()),plan['se_pp']**2,places=10)
                self.assertEqual(len([r for r in rows if r['run']=='ideal']),2)
                if name=='retain_plus10pct':
                    self.assertEqual(plan['budget'],current['budget']+round(.1*current['budget']))
                    self.assertTrue(all(r['added_shots']>=0 for r in rows))
                else:
                    self.assertEqual(plan['budget'],current['budget'])
                if name=='same_budget_min25':
                    self.assertTrue(all(r['expected_failures']>=25 for r in rows))
                self.assertLessEqual(plan['se_pp'],current['se_pp']+1e-10)
            self.assertLessEqual(plans['same_budget_optimal']['se_pp'],plans['same_budget_min25']['se_pp'])

    def test_shared_reference_and_overlapping_derivatives(self):
        counts, *_ = a.load()
        p = {k:v[0]/v[1] for k,v in counts.items()}
        for method in ('eq8','fig5c'):
            change, means, grad, _, _ = a.evaluate(p,method)
            # Joint perturbations test summed shared-reference and endpoint derivatives.
            for group in [[k for k in p if k[1]=='ideal'],
                          [k for k in p if k[1]=='A1' and k[2] in (220,230,240)]]:
                eps = 1e-5
                plus, minus = dict(p), dict(p)
                for k in group:
                    plus[k] *= 1+eps
                    minus[k] *= 1-eps
                numeric = (a.evaluate(plus,method)[0]-a.evaluate(minus,method)[0])/(2*eps)
                expected = sum(grad[k]*p[k] for k in group)
                self.assertAlmostEqual(numeric,expected,delta=1e-5*max(1,abs(expected)))

    def test_fit_derivative_and_negative_differences(self):
        q = [.78+.008*i+.025*math.sin(i*math.pi/2) for i in range(14)]
        for method in ('eq8','fig5c'):
            self.assertTrue(any(y<0 for x,y in a.coordinates(q,method)))
            value, gradient = a.fit(q,method)
            for i in range(14):
                plus,minus = q[:],q[:]
                plus[i] += 1e-6
                minus[i] -= 1e-6
                numeric = (a.fit(plus,method)[0]-a.fit(minus,method)[0])/2e-6
                self.assertAlmostEqual(numeric,gradient[i],places=6)

    def test_water_filling_and_boundaries(self):
        cont, integer = a.allocate([1,2,3],120,[1,1,1])
        self.assertEqual(integer,[20,40,60])
        self.assertEqual(cont,[20,40,60])
        cont, integer = a.allocate([1,2],100,[60,1])
        self.assertEqual(integer,[60,40])
        self.assertEqual(a.allocate([0,0],10,[5,5])[1],[5,5])
        self.assertEqual(a.allocate([1,2],10,[5,5])[1],[5,5])
        with self.assertRaises(ValueError):
            a.allocate([1,2],9,[5,5])
        for p in (0,.5,-.1):
            with self.assertRaises(ValueError):
                a.ler(p)
        with self.assertRaises(ValueError):
            a.fit([1]*14,'eq8')

    def test_kkt_marginals(self):
        for diag in self.result['diagnostics'].values():
            for name,plan in diag['allocations'].items():
                if name=='current':
                    continue
                free, bound = [], []
                for r in plan['counts']:
                    lower = r['current_shots'] if name=='retain_plus10pct' else (
                        math.ceil(25/r['p']) if name=='same_budget_min25' else 1)
                    marginal = r['gradient_pp_per_probability']**2*r['p']*(1-r['p'])/r['continuous_shots']**2
                    (free if r['continuous_shots']>lower+1e-4 else bound).append(marginal)
                self.assertTrue(free)
                self.assertLess(max(free)-min(free),max(free)*1e-10)
                self.assertTrue(all(v<=max(free)*(1+1e-10) for v in bound))

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as folder:
            output = Path(folder)/'nested/metrics.json'
            subprocess.run([sys.executable,'-B',str(SCRIPT),'--output',str(output)],check=True)
            result = json.loads(output.read_text())
            self.assertEqual(result['comparisons'],self.result['comparisons'])
            rows = a.read(output.parent/'comparison.csv')
            self.assertEqual(len(rows),2)
            self.assertFalse(result['paper_reproduced'])


if __name__=='__main__':
    unittest.main()
