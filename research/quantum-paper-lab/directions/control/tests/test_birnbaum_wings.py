"""Tests for the outer-wing Poisson-background diagnostic."""
import csv
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import birnbaum_wings as bw


class BackgroundDiagnosticTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.comparisons = bw.read_csv(bw.IDEAL / 'comparison.csv')
        cls.states = {float(r['x']): r for r in bw.read_csv(bw.IDEAL / 'states.csv')}
        cls.metrics = json.loads((bw.IDEAL / 'metrics.json').read_text())
        cls.records = bw.analyze(cls.comparisons, cls.states)
        cls.summary = bw.summarize(cls.records)

    def test_background_cannot_cross_poisson_limit(self):
        for g, target in ((0.5, 0.1), (2.0, -0.1), (0.5, 0), (2.0, 0)):
            self.assertIsNone(bw.g2_feasible_b(1., g, target, 0.)[0])

    def test_analytic_identity(self):
        """g'(b) identity against direct second-moment expression."""
        g, n, b = 0.141562, 1.299e-6, 3.0e-8
        expected = (g * n * n + b * b + 2 * n * b) / (n + b) ** 2
        gprime = 1 + (g - 1) * (n / (n + b)) ** 2
        self.assertAlmostEqual(gprime, expected, places=16)

    def test_b_from_g2_roundtrip(self):
        g, n = 0.131273, 1.71833e-6
        target = 0.1675
        b = bw.b_from_g2(n, g, target)
        self.assertGreater(b, 0)
        gprime = 1 + (g - 1) * (n / (n + b)) ** 2
        self.assertAlmostEqual(gprime, target, places=14)

    def test_direction_and_feasibility_split(self):
        """Four vertices are in the allowed direction, four are not."""
        self.assertEqual(len(self.records), 8)
        allowed = [r for r in self.records if r['direction_allowed']]
        self.assertEqual(len(allowed), 4)
        self.assertEqual(len([r for r in self.records if r['feasible']]), 4)
        self.assertTrue(all(r['feasible'] for r in allowed))
        self.assertTrue(all(not r['feasible'] for r in self.records
                            if not r['direction_allowed']))

    def test_common_background(self):
        """The four allowed vertices share one non-negative b interval,
        but no single b covers all eight vertices."""
        self.assertIsNotNone(self.summary['common_b_allowed_direction'])
        cb = self.summary['common_b_allowed_direction']
        self.assertGreater(cb['lo'], 0)
        self.assertGreater(cb['hi'], cb['lo'])
        self.assertIsNone(self.summary['common_b_all_vertices'])

    def test_each_side_has_two_allowed(self):
        for sign in (-1, 1):
            side = [r for r in self.records if sign * r['x'] > 0]
            self.assertEqual(len(side), 4)
            self.assertEqual(len([r for r in side if r['direction_allowed']]), 2)

    def test_physical_cross_checks(self):
        """Cutoff-4 states satisfy T = n/0.05 and g2 = factorial2/n^2."""
        for r in self.records:
            self.assertAlmostEqual(r['t_computed'], r['t_from_n'], places=20)
            self.assertAlmostEqual(r['g2_computed'], r['g2_from_factorial2'], places=13)

    def test_wings_are_outside_tolerance(self):
        for r in self.records:
            self.assertGreater(abs(r['x']), 1.43)
            self.assertGreater(abs(r['delta_log10_g2']), r['limit_log10_g2'])

    def test_consistent_with_archived_deltas(self):
        for r in self.records:
            row = next(c for c in self.comparisons
                       if c['quantity'] == 'log10_g2' and int(c['index']) == r['index'])
            self.assertAlmostEqual(r['computed_log10_g2'], float(row['computed']))
            self.assertAlmostEqual(r['paper_log10_g2'], float(row['paper']))

    def test_end_to_end_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'metrics.json'
            metrics = bw.main(['--output', str(out)])
            self.assertFalse(metrics['paper_reproduced'])
            self.assertEqual(len(metrics['per_vertex']), 8)
            compare = out.parent / 'comparison.csv'
            self.assertTrue(compare.exists())
            with compare.open() as fp:
                rows = list(csv.DictReader(fp))
            self.assertEqual(len(rows), 8)


if __name__ == '__main__':
    unittest.main()