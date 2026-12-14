"""Exact small cases and numerical failure regressions, no third-party packages."""
import csv
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dejmps_boundary as boundary


class BoundaryTests(unittest.TestCase):
    def test_exact_map_and_distance_identity(self):
        for state in ((F(51, 100), F(49, 100), F(0), F(0)),
                      (F(1, 2), F(1, 7), F(1, 5), F(11, 70)),
                      (F(3, 5), F(1, 10), F(1, 5), F(1, 10))):
            nxt, n = boundary.step(state)
            self.assertEqual(sum(nxt), 1)
            self.assertEqual(2*nxt[0]-1, (2*state[0]-1)*(1-2*state[1])/n)
            self.assertTrue(F(1, 2) <= n <= 1)
        nxt, n = boundary.step((F(3, 5), F(1, 10), F(1, 5), F(1, 10)))
        self.assertEqual(n, F(29, 50))
        self.assertEqual(nxt, (F(37, 58), F(2, 29), F(5, 58), F(6, 29)))

    def test_nonpositive_improvement_is_not_a_stop(self):
        state = (F(51, 100), F(49, 100), F(0), F(0))
        nxt, _ = boundary.step(state)
        self.assertLess(nxt[0], state[0])
        after, _ = boundary.step(nxt)
        self.assertGreater(after[0], nxt[0])
        rounded, _ = boundary.step((.5, .5, 0., 0.))
        self.assertEqual(rounded[0], .5)
        self.assertEqual(boundary.simulate(2, (1, 0, 0), limit=1)['status'], 'budget')
        self.assertEqual(boundary.simulate(2, (1, 0, 0))['status'], 'hit')

    def test_boundary_and_precision(self):
        for mode in ('stable', 'direct'):
            result = boundary.simulate(80, (500000, 500000, 0), 220, mode)
            self.assertEqual((result['status'], result['rounds']), ('hit', 536))
        before = boundary.simulate(80, (500000, 500000, 0), 220, limit=535)
        self.assertEqual(before['status'], 'budget')
        self.assertGreater(D(before['error']), boundary.TOL)
        result = boundary.simulate(0, (1, 999999, 0))
        self.assertEqual(result['status'], 'boundary_budget')
        self.assertEqual(D(result['boundary_max_drift']), 0)
        false_hit = boundary.simulate(0, (1, 999999, 0), 220, 'direct')
        self.assertEqual(false_hit['status'], 'hit')

    def test_efficiency_includes_pair_consumption(self):
        result = boundary.simulate(2, (0, 1, 0), limit=1)
        self.assertEqual(D(result['retained']), D('.2501'))
        self.assertEqual(result['status'], 'budget')

    def test_float_input_loses_distance(self):
        with localcontext() as ctx:
            ctx.prec = 120
            a, *_ = boundary.initial(80, (1, 1, 1))
            self.assertGreater(a, D('.5'))
            self.assertEqual(float(a), .5)
        self.assertEqual(boundary.simulate(80, (1, 1, 1), mode='float')['rounds'], 117)

    def test_outputs_deterministic_and_complete(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            output = Path(tmp)/'metrics.json'
            metrics = boundary.run(output)
            first = (output.read_bytes(), output.with_name('comparison.csv').read_bytes())
            boundary.run(output)
            self.assertEqual(first, (output.read_bytes(), output.with_name('comparison.csv').read_bytes()))
            self.assertEqual(json.loads(first[0]), metrics)
            self.assertFalse(metrics['paper_reproduced'])
            self.assertEqual(metrics['statuses'], {'boundary_budget': 13, 'hit': 104})
            with output.with_name('comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 117)
            self.assertEqual(len({(r['exponent'], r['shape']) for r in rows}), 117)
            self.assertEqual(metrics['float_first_hit_mismatches'], 50)


if __name__ == '__main__':
    unittest.main()
