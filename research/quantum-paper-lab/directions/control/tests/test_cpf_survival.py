"""Independent checks of physical survival-block fidelity for Fig. 2b.

Standard-library only.  cpf_survival imports cpf_modes and cpf_inputs, whose
per-branch results are already committed; these tests only exercise the new
physical joint normalisation (atomic input weight p times survival block).
"""
import json
import tempfile
import unittest
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import cpf_survival as cs
import cpf_modes as cm


def coeffs(modes, weights):
    r = cs.rationals(modes, weights)
    return r['projection'], r['trace'], r['survival']


class SurvivalTests(unittest.TestCase):
    def test_ideal_and_endpoints(self):
        # u0 = -f (CPF phase), all other modes equal f: F=1 for every p.
        modes = ([-1., 0.], [1., 0.], [1., 0.], [1., 0.])
        P, T, D = coeffs(modes, [1., 1.])
        for p in (0., .2, .5, .8, 1.):
            self.assertAlmostEqual(cs.evaluate(P, D, p), 1.)
            self.assertAlmostEqual(cs.evaluate(T, D, p), 1.)
        self.assertEqual(cs.windows_rational(P, D, 1., .0006), [[0., 1.]])
        with self.assertRaises(ValueError):
            cs.evaluate(P, D, 1.1)

    def test_p_half_matches_conditional_block(self):
        # Physical trace at p=1/2 must reproduce cpf_modes conditional fidelity.
        row = cs.solve(1., 120)
        old = cm.solve(1., 120, 3)
        self.assertAlmostEqual(cs.evaluate(row['trace'], row['survival'], .5),
                               old['F_cond'], places=12)

    def test_projection_closed_form(self):
        # F_proj(p) = [p(1-m)+(1-p)(1+n)]^2 / [2(p(G00+1)+(1-p)(G22+1))].
        row = cs.solve(1., 100)
        m, n, G00, G22 = (row['overlaps'][k] for k in ('m', 'n', 'G00', 'G22'))
        for p in (0., .25, .5, 1.):
            A = (p*(1-m) + (1-p)*(1+n)) / 2
            D = (p*(G00+1) + (1-p)*(G22+1)) / 2
            self.assertAlmostEqual(cs.evaluate(row['projection'],
                                               row['survival'], p), A*A/D)

    def test_trace_captures_orthogonal_coherence(self):
        # u2 orthogonal to f: projection loses it, time trace keeps it.
        modes = ([-1., 0.], [1., 0.], [0., 1.], [1., 0.])
        w = [1., 1.]
        P, T, D = coeffs(modes, w)
        self.assertAlmostEqual(cs.evaluate(P, D, 0.), .25)
        self.assertAlmostEqual(cs.evaluate(T, D, 0.), .5)
        self.assertAlmostEqual(cs.evaluate(P, D, 1.), 1.)
        self.assertAlmostEqual(cs.evaluate(T, D, 1.), 1.)
        for p in (0., .3, .5, .7, 1.):
            self.assertGreaterEqual(cs.evaluate(T, D, p) + 1e-14,
                                    cs.evaluate(P, D, p))

    def test_windows_rational_singleton_interval_empty(self):
        # F(p)=1/(1+p): paper 0.75 at p=1/3 exactly; a band gives an interval.
        N, D = [1., 0., 0.], [1., 1., 0.]
        self.assertEqual(cs.windows_rational(N, D, .75, 0.), [[1/3, 1/3]])
        lo = 1/.76 - 1
        hi = 1/.74 - 1
        win = cs.windows_rational(N, D, .75, .01)
        self.assertEqual(len(win), 1)
        self.assertAlmostEqual(win[0][0], lo)
        self.assertAlmostEqual(win[0][1], hi)
        self.assertEqual(cs.windows_rational(N, D, .1, .01), [])
        empty = cs.intersect([[[0., .2]], [[.3, 1.]]])
        self.assertEqual(empty, [])

    def test_value_range_and_physical_bounds(self):
        row = cs.solve(1., 150)
        D = row['survival']
        self.assertGreater(min(cs.quadratic(D, p) for p in (0., .5, 1.)), 0.)
        for metric in ('projection', 'trace'):
            lo, hi = cs.value_range(row[metric], D)
            self.assertGreaterEqual(lo + 1e-14, 0.)
            self.assertLessEqual(hi, 1. + 1e-14)
            self.assertLessEqual(lo, hi)

    def test_rk4_double_step_convergence(self):
        fine = cs.solve(1., 120)
        coarse = cs.solve(1., 120, h=.025)
        self.assertLess(fine['residual'], 1e-7)
        for metric in ('projection', 'trace', 'survival'):
            self.assertLess(sum(abs(x - y) for x, y in
                                zip(fine[metric], coarse[metric])), 1e-6)
        self.assertLess(abs(fine['Ps'] - coarse['Ps']), 1e-6)
        # Gram matrix is symmetric with non-negative diagonal.
        G = fine['gram']
        for i in range(4):
            for j in range(4):
                self.assertAlmostEqual(G[i][j], G[j][i], places=12)
            self.assertGreaterEqual(G[i][i], 0.)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            cs.solve(1., 100, h=.03)          # step must divide intervals
        with self.assertRaises(ValueError):
            cs.evaluate([1., 0., 0.], [1., 0., 0.], 1.3)

    def test_full_run_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            rows = cs.run(Path(d) / 'metrics.json')
        out = rows['comparison']
        self.assertTrue(rows['summaries']['1.0']['counts_at_half']['trace'] == 2)
        self.assertEqual(rows['summaries']['0.25']['counts_at_half']['Ps'], 5)
        for r in out:
            self.assertTrue(0. <= r['value'] <= 1.)
            self.assertEqual(r['within'], abs(r['value'] - r['paper']) <= r['tolerance'])
        names = {r['condition'] for r in out}
        for required in ('projection', 'trace', 'Ps', 'Pe_equal'):
            self.assertIn(required, names)
        # Because the five-T intersection is empty, no common-p rows are emitted.
        self.assertNotIn('projection_common_p', names)
        # All-per-p exclusion is the expected finding for every a.
        for a in ('1.0', '0.5', '0.25'):
            for m in ('projection', 'trace'):
                self.assertEqual(rows['summaries'][a][m]['intersection'], [])

    def test_output_json_and_csv(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'metrics.json'
            cs.run(out)
            metrics = json.loads(out.read_text())
            csv_text = out.with_name('comparison.csv').read_text()
            self.assertEqual(len(csv_text.splitlines()) - 1,
                             len(metrics['comparison']))
            self.assertFalse(metrics['paper_reproduced'])
            self.assertEqual(metrics['main_a'], 1.)
            self.assertIn('reference_sha256', metrics)
            self.assertIn('dependency_sha256', metrics)


if __name__ == '__main__':
    unittest.main()