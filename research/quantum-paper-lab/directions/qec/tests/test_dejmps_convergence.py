"""Independent exact checks for DEJMPS convergence on A>1/2 (stdlib only).

The identity and monotonicity statements are checked with Fraction arithmetic,
independently of the Decimal trajectories in dejmps_convergence.
"""
import csv
import json
import os
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import dejmps_convergence as conv


def step(state):
    a, b, c, d = state
    n = (a + b) ** 2 + (c + d) ** 2
    return ((a * a + b * b) / n, 2 * c * d / n,
            (c * c + d * d) / n, 2 * a * b / n), n


def v_of(state):
    return (2 * state[0] - 1) * (1 - 2 * state[1])


def factor_of(state):
    a, b, c, d = state
    s = a + b
    n = s * s + (1 - s) * (1 - s)
    return (s * s + (c - d) * (c - d)) / (n * n)


INTERIOR_TESTS = (
    (F(501, 1000), F(499, 1000), F(0), F(0)),
    (F(3, 5), F(2, 5), F(0), F(0)),           # s=1, v=0: flat then strict
    (F(51, 100), F(24, 100), F(10, 100), F(15, 100)),
    (F(9, 10), F(1, 20), F(1, 20), F(0)),
)
BOUNDARY_TESTS = (
    (F(1, 2), F(1, 4), F(1, 4), F(0)),        # s=3/4
    (F(1, 2), F(0), F(1, 4), F(1, 4)),        # s=1/2, v=0
)


def coarse_grid():
    for a in range(51, 100):
        for b in range(0, 100 - a, 2):
            for c in range(0, 100 - a - b, 2):
                yield (F(a, 100), F(b, 100), F(c, 100),
                       F(100 - a - b - c, 100))
    yield (F(51, 100), F(49, 100), F(0), F(0))
    yield (F(501, 1000), F(499, 1000), F(0), F(0))
    yield (F(3, 5), F(1, 10), F(1, 10), F(1, 5))
    yield (F(9, 10), F(1, 20), F(1, 20), F(0))


class ConvergenceTests(unittest.TestCase):
    def test_identity_and_monotone_on_grid(self):
        """V' = V*(s^2+(C-D)^2)/N^2 exactly; V never decreases; x exact."""
        checked = 0
        for state in coarse_grid():
            nxt, n = step(state)
            s = state[0] + state[1]
            self.assertEqual(sum(nxt), 1)
            self.assertEqual(2 * nxt[0] - 1,
                             (2 * state[0] - 1) * (1 - 2 * state[1]) / n)
            self.assertEqual(s - n, (1 - s) * (2 * s - 1))
            self.assertEqual(v_of(nxt), v_of(state) * factor_of(state))
            self.assertGreaterEqual(v_of(nxt), v_of(state))
            self.assertGreaterEqual(factor_of(state), 1)
            checked += 1
        self.assertGreaterEqual(checked, 1000)
        # no state in the open simplex maps to non-positive V
        self.assertEqual(v_of((F(1, 2), F(1, 4), F(1, 8), F(1, 8))), 0)

    def test_flat_only_on_s1_separatrix_edge(self):
        for state in coarse_grid():
            flat = factor_of(state) == 1
            edge = state[0] + state[1] == 1 and state[2] == state[3] == 0
            self.assertEqual(flat, edge)

    def test_two_step_strict_increase_interior(self):
        for state in INTERIOR_TESTS:
            first, _ = step(state)
            second, _ = step(first)
            self.assertGreaterEqual(v_of(first), v_of(state))
            self.assertGreater(v_of(second), v_of(state))
            self.assertFalse(factor_of(state) == 1 and factor_of(first) == 1)

    def test_boundary_v_stays_zero(self):
        for state in BOUNDARY_TESTS:
            self.assertEqual(sum(state), 1)
            self.assertEqual(v_of(state), 0)
            first, _ = step(state)
            self.assertEqual(sum(first), 1)
            self.assertEqual(v_of(first), 0)
            # strict two-step increase is interior-only; here V stays 0
            second, _ = step(first)
            self.assertEqual(v_of(second), 0)
        # the two flat boundary edges have ratio factor exactly 1
        self.assertEqual(factor_of((F(1, 2), F(1, 2), F(0), F(0))), 1)
        self.assertEqual(factor_of((F(1, 2), F(0), F(1, 4), F(1, 4))), 1)

    def test_positive_factor_margin_is_not_clipped(self):
        result = conv.simulate('grid', None, 85, (1, 1, 1), 220)
        # A late step can approach one, but the final factor stays above one.
        self.assertGreater(D(result['min_v_factor']), 1)

    def test_a_can_decrease(self):
        nxt, _ = step((F(51, 100), F(49, 100), F(0), F(0)))
        self.assertLess(nxt[0], F(51, 100))
        result = conv.simulate('near', 2, None, (1, 0, 0), 220)
        self.assertGreater(result['decreases'], 0)

    def test_boundary_separatrix_exact(self):
        for weights in ((1, 0, 0), (0, 1, 1)):
            result = conv.simulate('boundary', None, None, weights, 220)
            self.assertEqual(result['status'], 'boundary_budget')
            self.assertEqual(result['rounds'], conv.LIMIT)
            self.assertEqual(D(result['boundary_max_drift']), 0)
            self.assertEqual(D(result['error']), D('0.5'))

    def test_slowest_rounds_match_boundary_record(self):
        result = conv.simulate('near', 80, None, (500000, 500000, 0), 220)
        self.assertEqual((result['status'], result['rounds']), ('hit', 536))
        low = conv.simulate('near', 80, None, (500000, 500000, 0), 120)
        self.assertEqual((low['status'], low['rounds']), ('hit', 536))
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            metrics = conv.run(Path(tmp) / 'm.json')
            slow = metrics['rounds']['near']['slowest_inputs']
            self.assertEqual(len(slow), 5)
            self.assertTrue(any(r['shape'] == 'BC-500000'
                                for r in slow if r['exponent'] == 80))
            self.assertEqual(metrics['rounds']['near']['slowest'], 536)
            self.assertEqual(metrics['rounds']['near']['fastest'], 10)

    def test_outputs_deterministic_rectangular_complete(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR')) as tmp:
            output = Path(tmp) / 'metrics.json'
            metrics = conv.run(output)
            first = (output.read_bytes(),
                     output.with_name('comparison.csv').read_bytes())
            conv.run(output)
            self.assertEqual(first, (output.read_bytes(),
                                     output.with_name('comparison.csv')
                                     .read_bytes()))
            self.assertEqual(json.loads(first[0]), metrics)
            self.assertFalse(metrics['paper_reproduced'])
            self.assertEqual(metrics['total'], 442)
            self.assertEqual(metrics['interior'], 429)
            self.assertEqual(metrics['boundary'], 13)
            self.assertEqual(metrics['statuses'],
                             {'hit': 429, 'boundary_budget': 13})
            self.assertEqual(D(metrics['boundary_max_drift']), 0)
            flat = metrics['identity_checks']['max_consecutive_unit_factors']
            self.assertLessEqual(flat, 1)
            for key in ('max_v_fall', 'max_v_identity_error', 'max_normalization_error'):
                self.assertLess(D(metrics['identity_checks'][key]), D('1e-215'))
            with output.with_name('comparison.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 442)
            prior = Path(__file__).resolve().parents[1] / 'results/dejmps-boundary-20261215/comparison.csv'
            with prior.open() as stream:
                reference = {(r['exponent'], r['shape']): r for r in csv.DictReader(stream)}
            near = [r for r in rows if r['kind'] == 'near']
            self.assertEqual(len(near), 104)
            for r in near:
                old = reference[r['exponent'], r['shape']]
                self.assertEqual(old['decimal_rounds'], r['rounds'])
                self.assertEqual(D(old['decimal_retained']), D(r['retained']))
            self.assertTrue(all(set(row) == set(conv.FIELDS) for row in rows))
            self.assertNotIn(b'\r', output.with_name('comparison.csv')
                             .read_bytes())


if __name__ == '__main__':
    unittest.main()
