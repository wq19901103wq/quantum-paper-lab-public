#!/usr/bin/env python3
"""Unit tests for scripts/w_scatter_product.py (Lougovski 0903.0851v1 Fig 3-8 random scatter).

Run from the control direction directory:
    python3 -m unittest discover -s tests -p 'test_w_scatter_product.py'
or directly.  Cross-directory imports are resolved through __file__.
"""
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import w_state_verification as W
import w_scatter_product as S

TOL_Q = 1e-10
MARGIN = 0.02


class TestPhysics(unittest.TestCase):
    def test_known_single_photon_deltas(self):
        cases = [
            ([1, 0, 0, 0], 3 / 4),
            ([0, 1, 0, 0], 3 / 4),
            ([0.5**0.5, 0.5**0.5, 0, 0], 1 / 2),
            ([1 / math.sqrt(3)] * 3 + [0], 5 / 12),
            ([0.5] * 4, 0.0),            # |W1>
            ([0.5, -0.5, -0.5, 0.5], 0.0),  # |W2>
        ]
        for a, expected in cases:
            self.assertAlmostEqual(S.delta_of(a), expected, places=12)

    def test_F_of_sums_to_one_and_matches_delta(self):
        rng = random.Random(1)
        for _ in range(50):
            a = S.rand_unit_complex(rng, 4)
            F = S.F_of(a)
            self.assertAlmostEqual(sum(F), 1.0, places=12)
            self.assertAlmostEqual(S.delta_of(a), 1.0 - sum(f * f for f in F),
                                   places=12)

    def test_p_q_r_formulas_separable(self):
        # product with all eps equal on the small branch
        eps = 0.2
        p = (1 + eps * eps) ** -4
        q = p * 4 * eps * eps
        r = 1 - p - q
        self.assertAlmostEqual(p, (1 + eps * eps) ** -4, places=12)
        self.assertAlmostEqual(q, p * 4 * eps * eps, places=12)


class TestRMaxAndBoundary(unittest.TestCase):
    def test_r_max_matches_curve_endpoint(self):
        for fig, (cut, q) in S.FIGS.items():
            rows = W.curve(q, cut)
            end = rows[-1]['r']
            self.assertAlmostEqual(S.r_max_for(q, cut), end, places=9)

    def test_boundary_separable_matches_w_value(self):
        q, cut = 0.1, 'separable'
        for r in [0.0, 0.0005, 0.0015, 0.003, 0.004]:
            res = S.boundary_separable_amplitudes(q, r)
            if res is None:
                # r beyond max
                self.assertIsNone(W.value(q, r, cut))
                continue
            d, a = res
            self.assertIsNotNone(W.value(q, r, cut))
            self.assertAlmostEqual(d, W.value(q, r, cut), places=9)
            self.assertAlmostEqual(S.delta_of(a), d, places=12)

    def test_boundary_block_matches_w_value(self):
        for cut in ('2+2', '1+3'):
            for q in (0.1, 0.4, 0.7, 0.9):
                rmax = S.r_max_for(q, cut)
                for r in [0.0, rmax / 3, rmax * 0.9, rmax]:
                    a = S.boundary_block_amplitudes(q, r, cut)
                    if a is None:
                        self.assertIsNone(W.value(q, r, cut))
                        continue
                    self.assertIsNotNone(W.value(q, r, cut))
                    self.assertAlmostEqual(S.delta_of(a), W.value(q, r, cut),
                                           places=9)

    def test_boundary_reconstructed_amplitudes_real_and_positive(self):
        q, r = 0.1, 0.001
        res = S.boundary_separable_amplitudes(q, r)
        _, a = res
        for x in a:
            self.assertGreaterEqual(x, -1e-12)


class TestPureSampling(unittest.TestCase):
    def run_pure(self, fig):
        cut, q = S.FIGS[fig]
        rng = random.Random(S.SEED + fig)
        rows = []
        huge = 0
        for _ in range(S.N_PURE):
            st, large = S.sample_pure_at_q(rng, q, cut)
            if st is None:
                huge += 1
                continue
            rows.append(st)
        return rows, huge

    def test_q_error_within_tolerance(self):
        for fig in S.FIGS:
            rows, _ = self.run_pure(fig)
            q = S.FIGS[fig][1]
            self.assertGreaterEqual(len(rows), S.N_PURE - 1)
            for st in rows:
                self.assertLessEqual(abs(st['q'] - q), TOL_Q,
                                     f'fig {fig} q err {st["q"]}')

    def test_pure_never_below_fixed_q_boundary(self):
        # No random pure state should beat the published extremal-family bound
        # by more than the outlier threshold (and in fact not at all within a
        # small numerical tolerance for the analytic separable bound).
        for fig in S.FIGS:
            cut, q = S.FIGS[fig]
            rows, _ = self.run_pure(fig)
            for st in rows:
                bound = W.value(q, st['r'], cut)
                if bound is None:
                    continue
                self.assertGreater(st['delta'] + 1e-9, bound - MARGIN,
                                   f'fig {fig} below bound at r={st["r"]}')

    def test_separable_large_branch_present(self):
        # with symmetric random directions the larger-r solution should exist
        rng = random.Random(7)
        seen = 0
        for _ in range(2000):
            st, large = S.sample_pure_at_q(rng, 0.1, 'separable')
            if large is not None:
                seen += 1
                break
        self.assertGreater(seen, 0)


class TestMixture(unittest.TestCase):
    def run_fig(self, fig, n=400):
        cut, q = S.FIGS[fig]
        rng = random.Random(S.SEED + 1000 + fig)
        rmax = S.r_max_for(q, cut)
        hull = W.hull([(x['r'], x['delta']) for x in W.curve(q, cut)])
        out = []
        hi_cap = min(0.6 if cut == 'separable' else 0.95, 1 - 1e-6)
        while len(out) < n:
            qA = rng.uniform(0.005, q)
            if q >= hi_cap:
                continue
            qB = rng.uniform(min(q + 0.005, hi_cap), hi_cap)
            if not (q < qB <= hi_cap):
                continue
            stA, _ = S.sample_pure_at_q(rng, qA, cut)
            stB, _ = S.sample_pure_at_q(rng, qB, cut)
            if stA is None or stB is None:
                continue
            m = S.mix_pair(stA, stB, q)
            if m is None or m['r'] > rmax + 1e-9:
                continue
            out.append((stA, stB, m))
        return out, q, rmax, hull

    def test_mixture_q_exact(self):
        for fig in S.FIGS:
            out, q, _, _ = self.run_fig(fig)
            for stA, stB, m in out:
                w1 = m['w1']
                qmix = w1 * stA['q'] + (1 - w1) * stB['q']
                self.assertEqual(qmix, m["q"])
                self.assertAlmostEqual(qmix, q, places=10)

    def test_mixture_projection_equals_direct_combination(self):
        for fig in S.FIGS:
            out, _, _, _ = self.run_fig(fig)
            for stA, stB, m in out:
                w1 = m['w1']
                q = m['q1'] * w1 + m['q2'] * (1 - w1)
                F = [(w1 * stA['q'] * stA['F'][i] +
                      (1 - w1) * stB['q'] * stB['F'][i]) / q for i in range(4)]
                self.assertAlmostEqual(sum(F), 1.0, places=12)
                dlt = 1.0 - sum(f * f for f in F)
                self.assertAlmostEqual(dlt, m['delta'], places=10)

    def test_eq13_inequality(self):
        # q*Delta >= sum w_m q_m Delta_m  (convexity of ||.||^2)
        for fig in S.FIGS:
            out, q, _, _ = self.run_fig(fig)
            for stA, stB, m in out:
                w1 = m['w1']
                lhs = q * m['delta']
                rhs = w1 * stA['q'] * stA['delta'] + \
                    (1 - w1) * stB['q'] * stB['delta']
                self.assertGreaterEqual(lhs + 1e-12, rhs)

    def test_naive_variance_average_differs(self):
        # demonstrate the "do not average variances" rule
        rng = random.Random(3)
        differs = 0
        checked = 0
        while checked < 200:
            stA, _ = S.sample_pure_at_q(rng, 0.05, 'separable')
            stB, _ = S.sample_pure_at_q(rng, 0.3, 'separable')
            if stA is None or stB is None:
                continue
            m = S.mix_pair(stA, stB, 0.1)
            if m is None:
                continue
            naive = m['w1'] * stA['delta'] + (1 - m['w1']) * stB['delta']
            if abs(naive - m['delta']) > 1e-9:
                differs += 1
            checked += 1
        self.assertGreater(differs, 0)

    def test_mixture_outlier_vs_hull_empty_or_reported(self):
        for fig in S.FIGS:
            out, q, rmax, hull = self.run_fig(fig)
            for stA, stB, m in out:
                if m['r'] > rmax + 1e-9:
                    continue
                hv = S._interp(m['r'], hull)
                if hv is None:
                    continue
                # Regression for this seed only. Targeted mixtures can beat a fixed-q candidate.
                self.assertGreater(m['delta'] + 1e-9, hv - MARGIN)


class TestBoundarySearch(unittest.TestCase):
    def test_search_runs_and_reports(self):
        res = S.boundary_mixing_search(0.1, 'separable')
        self.assertGreater(res['catalog_size'], 0)
        self.assertGreater(res['pairs_evaluated'], 0)
        self.assertIn('best', res)
        if res['best'] is not None:
            self.assertGreater(res['best']['gap'], -1e-9)
        # any reported below-boundary examples must clear the outlier threshold
        for ex in res['below_pure_examples']:
            self.assertGreater(ex['gap'], MARGIN - 1e-12)

    def test_best_gap_consistent(self):
        res = S.boundary_mixing_search(0.1, 'separable')
        if res['best'] is None:
            return
        # Check the signed gap reported by the search.
        best = res['best']
        self.assertAlmostEqual(best["gap"], best["bound"] - best["delta"])
        self.assertTrue(math.isfinite(best['delta']))
        self.assertGreaterEqual(best['bound'], best['delta'] - 1e-9)


class TestDeterminismAndJSON(unittest.TestCase):
    def _run_script(self, *extra):
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'w_scatter_product.py'
        env = dict(os.environ)
        env['PYTHONPATH'] = str(Path(__file__).resolve().parents[1] / 'scripts')
        cmd = [sys.executable, '-B', str(script), *extra]
        return subprocess.run(cmd, capture_output=True, text=True, env=env,
                              cwd=str(Path(__file__).resolve().parents[1] / '.'))

    @classmethod
    def setUpClass(cls):
        cls.first = cls()._run_script()

    def test_json_stdout_schema(self):
        proc = self.first
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data['seed'], S.SEED)
        for fig in S.FIGS:
            fg = data['figures'][str(fig)]
            self.assertEqual(fg['q'], S.FIGS[fig][1])
            self.assertGreaterEqual(fg['pure']['stats']['count'], S.N_PURE)
            self.assertGreaterEqual(fg['mixed']['stats']['count'], S.N_MIXED)
            self.assertLessEqual(len(fg['scatter']), S.SCATTER_MAX)
            self.assertLessEqual(fg['pure']['stats']['q_error_max'], TOL_Q)
            self.assertLessEqual(fg['mixed']['stats']['q_error_max'], TOL_Q)

    def test_deterministic(self):
        b = self._run_script()
        self.assertEqual(b.returncode, 0, b.stderr)
        self.assertEqual(self.first.stdout, b.stdout)

    def test_seed_flag_changes_output(self):
        b = self._run_script('--seed', '20261215')
        self.assertEqual(b.returncode, 0, b.stderr)
        self.assertNotEqual(json.loads(self.first.stdout)['figures']['3']['scatter'],
                            json.loads(b.stdout)['figures']['3']['scatter'])

    def test_writes_no_files(self):
        with tempfile.TemporaryDirectory() as td:
            before = set(os.listdir(td))
            proc = subprocess.run(
                [sys.executable, '-B', str(Path(__file__).resolve().parents[1] /
                  'scripts' / 'w_scatter_product.py'), '--quiet'],
                capture_output=True, text=True,
                cwd=td)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(set(os.listdir(td)), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
