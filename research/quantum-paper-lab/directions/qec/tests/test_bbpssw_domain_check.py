"""Regression and independent geometric checks of the gate-based comparison."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import bbpssw_domain_check as check
import bbpssw_domain as bell
sys.path.pop(0)


class GateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = {m: check.clip(list(check.sample(m))) for m in check.METHODS}
        cls.points = list(check.vertices())
        cls.rows = check.score(cls.lines, cls.points)
        cls.checks = [check.formula_checks(i/200) for i in range(100, 201)]

    def test_axis_is_not_square(self):
        self.assertEqual(check.distances((0, 1), [(0, 0), (1, 1)]), (1., .5))
        self.assertEqual(check.distances((.5, .5), [(0, 0), (0, 0), (1, 0)]), (.5, .5))
        self.assertEqual(check.distances((.5, .5), [(0, 0), (0, 1)]), (.5, .5))

    def test_onset(self):
        x, y = self.lines['D0'][0]
        self.assertEqual(y, 0)
        self.assertAlmostEqual(check.gates.simulate(check.f_at(x), 'D0')[0], .001, places=13)
        self.assertAlmostEqual(x, .704944291334526, places=13)
        self.assertAlmostEqual(self.lines['DM'][0][1], .06600673148545, places=13)

    def test_agreement_with_segment_intersection(self):
        for r in self.rows:
            line = self.lines[r['method']]
            segments = list(zip(line, line[1:]))
            for key, eps, box in [('visual', .002, False), ('rounded', 5e-6, True)]:
                self.assertEqual(r[key], bell.within(r['x'], r['y'], segments, eps, box))

    def test_regression(self):
        result = check.summary(self.rows, self.checks)
        self.assertTrue(result['paper_reproduced'])
        self.assertEqual(result['vertex']['rounded'], 78)
        self.assertEqual(result['midpoint']['visual'], 106)
        self.assertLess(result['vertex']['max_axis_distance'], .000725)

    def test_reject_missing_or_failing_inputs(self):
        with self.assertRaises(ValueError):
            check.score(self.lines, self.points[1:])
        for rows, checks in (([dict(self.rows[0], visual=False)] + self.rows[1:], self.checks),
                             (self.rows, self.checks[:-1]),
                             (self.rows, [dict(self.checks[0], p_delta=2e-12)] + self.checks[1:])):
            self.assertFalse(check.summary(rows, checks)['paper_reproduced'])


if __name__ == '__main__':
    unittest.main()
