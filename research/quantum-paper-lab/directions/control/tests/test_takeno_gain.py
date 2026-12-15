import csv
import importlib.util
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'scripts/takeno_gain.py'
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location('gain', SCRIPT)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


class GainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = g.run()

    def test_interval_enclosure_and_ratio(self):
        rng = random.Random(421)
        for k in (1, 2*math.pi):
            for _ in range(200):
                a, b = sorted([rng.random(), rng.random()])
                c, d = sorted([rng.random(), rng.random()])
                enclosure = g.enclosure(a, b, c, d, k)
                for x, loss in ((a, c), (b, d), ((a+b)/2, (c+d)/2)):
                    db = g.s.spectrum(x, loss, k)
                    linear = [(1+g.s.NOISE)*10**(v/10)-g.s.NOISE for v in db]
                    for v, (lo, hi) in zip(linear, enclosure):
                        self.assertLessEqual(lo, v)
                        self.assertLessEqual(v, hi)
                x, loss = .6, .0038
                measured = [(1+g.s.NOISE)*10**(v/10)-g.s.NOISE
                            for v in g.s.spectrum(x, loss, k)]
                q = g.s.Q
                vs = ((1-q)*measured[0]-q*measured[1])/(1-2*q)
                va = ((1-q)*measured[1]-q*measured[0])/(1-2*q)
                b2 = (2e6*k*.5/(299792458*(.123+loss)))**2
                self.assertAlmostEqual((1-vs)/(va-1),
                                       ((1-x)**2+b2)/((1+x)**2+b2), places=13)

    def test_all_endpoint_brackets_and_witnesses(self):
        m = self.metrics
        for p in m['points']:
            for name, k in (('printed', 1), ('angular', 2*math.pi)):
                for domain, upper in (('low_loss', .01), ('broad_loss', 1)):
                    pr = p['models'][name][domain]
                    self.assertTrue(pr['converged'])
                    for edge in ('minimum', 'maximum'):
                        v = pr[edge]
                        self.assertLessEqual(v['bracket_width'], g.XTOL)
                        w = v['witness']
                        self.assertTrue(0 <= w['loss'] <= upper)
                        self.assertLessEqual(max(abs(a-b) for a, b in zip(
                            g.s.spectrum(w['x'], w['loss'], k), p['paper_db'])), g.s.TOL+1e-10)
                    # Independent exact fixed-x solver at either side of global bounds.
                    for x in (pr['x_outer_hull'][0]-1e-6, pr['x_outer_hull'][1]+1e-6):
                        if 0 <= x <= 1:
                            self.assertFalse(g.s.allowed(x, 0, k, p['paper_db'], upper=upper)['common'])
                    w = pr['threshold_178_182_witness']
                    if w:
                        self.assertTrue(178 <= w['threshold_mw'] <= 182)
                        for lo, hi in w['loss_intervals']:
                            loss = (lo+hi)/2
                            self.assertLessEqual(max(abs(a-b) for a, b in zip(
                                g.s.spectrum(w['x'], loss, k), p['paper_db'])), g.s.TOL+1e-10)

    def test_results_and_baselines(self):
        m = self.metrics
        self.assertEqual(len(self.rows), 188)
        self.assertEqual(m['baseline_summary']['angular']['common_loss_broad_domain_pairs'], 7)
        self.assertEqual(m['baseline_summary']['printed']['common_loss_broad_domain_pairs'], 4)
        for models in m['common_threshold'].values():
            for common in models.values():
                self.assertTrue(common['empty_proved_by_outer_hulls'])
                self.assertTrue(common['all_converged'])
        self.assertTrue(m['measured_100mw']['angular']['gain_18_7_included'])
        self.assertFalse(m['measured_100mw']['printed']['gain_18_7_included'])
        self.assertAlmostEqual(m['measured_equivalent_threshold_mw'], 169.210852, places=5)
        for name, expected in (('printed', (218.58506, 224.53310)),
                               ('angular', (177.41959, 186.20950))):
            actual = m['points'][-1]['models'][name]['broad_loss']['threshold_outer_hull_mw']
            for a, e in zip(actual, expected):
                self.assertAlmostEqual(a, e, places=4)

    def test_empty_and_budget_are_distinct(self):
        impossible = g.endpoint([50, -50], 1, .01)
        self.assertTrue(impossible['proven_empty'])
        limited = g.endpoint([-9, 15], 2*math.pi, .01, budget=0)
        self.assertFalse(limited['converged'])
        self.assertFalse(limited['proven_empty'])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/'nested'/'metrics.json'
            subprocess.run([sys.executable, '-B', str(SCRIPT), '--output', str(output)], check=True)
            self.assertEqual(json.loads(output.read_text()), self.metrics)
            with (output.parent/'comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), len(self.rows))


if __name__ == '__main__':
    unittest.main()
