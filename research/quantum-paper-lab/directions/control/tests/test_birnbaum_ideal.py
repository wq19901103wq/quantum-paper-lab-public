"""Check the original vertices, convergence, and independent steady-state replay."""
import csv
import json
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import birnbaum_ideal as bi


class IdealSpectrumTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = bi.REFERENCE.parent
        cls.metrics = json.loads((root/'metrics.json').read_text())
        cls.points = bi.data()
        with (root/'states.csv').open() as fp:
            cls.raw = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(fp)]
        cls.checked, cls.fixes = bi.refine_invalid(cls.raw)

    def test_all_vertices_and_seams(self):
        metrics, rows = bi.compare(self.points, self.checked)
        self.assertEqual(len(rows), 795)
        self.assertEqual(metrics['detunings'], 557)
        self.assertFalse(metrics['unconverged'])
        self.assertLess(metrics['max_relative_change'], .01)
        for name, values in [('T', (291, 286, 291)), ('log10_g2', (504, 499, 496))]:
            curve = metrics['curves'][name]
            self.assertEqual(tuple(curve[key] for key in ('vertices', 'unique', 'passed')), values)
        failed = [r for r in rows if not r['passed']]
        self.assertTrue(all(abs(r['x']) > 1.43 for r in failed))
        self.assertEqual(sum(r['x'] < 0 for r in failed), 4)
        with self.assertRaises(ValueError):
            bi.compare(self.points, self.checked[:-1])

    def test_numerical_refinement(self):
        failed = [r for r in self.raw if r['n4_hermiticity'] >= 1e-9]
        self.assertEqual([r['x'] for r in failed], [r['x'] for r in self.fixes])
        self.assertEqual(len(failed), 3)
        for row in failed:
            with self.assertRaises(ValueError):
                bi.check(row)
        for row in self.fixes:
            self.assertLess(row['hermiticity'], 1e-9)
            self.assertLess(abs(row['g2_relative_change']), 1e-7)
            self.assertTrue(bi.valid(row))

    def test_diagnostic_guards(self):
        for key, val in [('n4_trace_error', .01), ('n3_factorial2', -1), ('n4_g2', 0)]:
            with self.assertRaises(ValueError):
                bi.check({**self.checked[0], key: val})

    def test_independent_peak(self):
        old = min(self.checked, key=lambda r: abs(r['x']+1))
        new = bi.solve(old['x'])
        bi.check(new)
        for key in ('n4_transmission', 'n4_g2'):
            self.assertTrue(math.isclose(old[key], new[key], rel_tol=1e-6))
        self.assertLess(new['n4_g2'], self.metrics['poisson_g2'])


if __name__ == '__main__':
    unittest.main()
