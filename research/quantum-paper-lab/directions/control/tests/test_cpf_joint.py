"""Independent verification of cpf_joint.py; Python standard library only.

The cross-checks are deliberately independent of the frequency-domain spectral
code inside cpf_joint.py:
  * a time-domain fourth-order Runge--Kutta integration of the coupled ODEs
    recomputes m, n, F and P_s and is compared with the frequency result;
  * the per-mode energy identity |R|^2 + 2 a gamma |E|^2 = 1 is tested
    directly from the transfer function;
  * the analytic monotonicity condition is re-derived and re-checked;
  * the loss-feasible interval endpoints are verified against their defining
    tolerance equations, and the anchor a=0.25 is checked against every loss
    target;
  * the strict fidelity lower bound is recomputed from its stated ingredients
    and checked to be a true lower bound against direct evaluation.
Run: python3 -B -m unittest discover -s tests -p 'test_cpf_joint.py'
"""

import sys
import json
import math
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import cpf_joint as cpf
TOL = 1e-5  # cross-method agreement


def _weights(nint, h):
    """Trapezoid weights for nint uniform intervals (nint+1 samples)."""
    return [.5 * h if i in (0, nint) else h for i in range(nint + 1)]


def _rk4(c, b, g, decay, h, f0, fm, f1):
    """One RK4 step: c' = -c/2 - g B - f,  B' = g c - decay B."""

    def rhs(x, y, f):
        return -.5 * x - g * y - f, g * x - decay * y

    k1 = rhs(c, b, f0)
    k2 = rhs(c + h * k1[0] / 2, b + h * k1[1] / 2, fm)
    k3 = rhs(c + h * k2[0] / 2, b + h * k2[1] / 2, fm)
    k4 = rhs(c + h * k3[0], b + h * k3[1], f1)
    return (c + h * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]) / 6,
            b + h * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]) / 6)


def time_domain(a, T, g, gamma, h=.0125, tail=80.):
    """Independent RK4 integration of the model; returns m, n, F, P_s.

    f(t) = N exp[-(t-T/2)^2/(T/5)^2] on [0,T], normalised by trapezoid
    quadrature to unit norm; afterwards integrates zero drive for 80/kappa.
    The empty branch (g=0) and the coupled branch advance with the same step.
    Norms, overlaps and the loss P_s = int 2 a gamma |B|^2 all use trapezoid
    weights on the combined [0, T+80] grid.
    """
    n = int(round(T / h))
    m = int(round(tail / h))
    if abs(n * h - T) + abs(m * h - tail) > 1e-9:
        raise ValueError('step must divide pulse and tail intervals')

    def raw(t):
        return math.exp(-((t - T / 2) / (T / 5)) ** 2)

    ts = [i * h for i in range(n + 1)] + [T + j * h for j in range(1, m + 1)]
    norm = math.sqrt(h * sum(w * raw(t) ** 2 for w, t in
                             zip([.5] + [1.] * (n - 1) + [.5],
                                 ts[:n + 1])))

    def drive(t):
        return raw(t) / norm if t <= T else 0.

    c0 = c = b = 0.
    r0_list, rc_list, b_list, f_list = [], [], [], []
    for i, t0 in enumerate(ts):
        fv = drive(t0)
        f_list.append(fv)
        r0_list.append(fv + c0)
        rc_list.append(fv + c)
        b_list.append(b)
        if i < len(ts) - 1:
            c0 = _rk4(c0, 0., 0., 0., h, drive(t0), drive(t0 + h / 2),
                      drive(t0 + h))[0]
            c, b = _rk4(c, b, g, a * gamma, h, drive(t0), drive(t0 + h / 2),
                        drive(t0 + h))

    wts = _weights(len(ts) - 1, h)

    def overlap(r):
        s = sum(w * x * y for w, x, y in zip(wts, r, f_list))
        nr = math.sqrt(sum(w * x * x for w, x in zip(wts, r)))
        return s / nr

    mval = overlap(r0_list)
    nval = overlap(rc_list)
    loss = sum(w * 2 * a * gamma * x * x for w, x in zip(wts, b_list))
    return dict(m=mval, n=nval, F=((2 - mval + nval) / 4) ** 2, Ps=loss)


class TransferConservativeTests(unittest.TestCase):
    def test_per_mode_energy_conservation(self):
        for a in (0.1, 0.25, 1., 3.):
            for w in (0., .05, .3, 1., 2., 8.):
                r, e = cpf.transfer(w, 3, 1., a)
                self.assertAlmostEqual(abs(r) ** 2 + 2 * a * abs(e) ** 2, 1,
                                       places=13)
        r0, e0 = cpf.transfer(.3, 0, 1., .25)
        self.assertAlmostEqual(abs(r0), 1, places=14)
        self.assertEqual(e0, 0)

    def test_cauchy_ingredients(self):
        for a in (0.2, 0.25, 0.26):
            for w in (0., .1, .3, .8):
                r, _ = cpf.transfer(w, 3, 1., a)
                self.assertLessEqual(abs(r), 1.0000000001)
                self.assertLessEqual(r.real, 1.0000000001)


class FrequencyTimeCrossCheckTests(unittest.TestCase):
    def test_time_and_frequency_agree(self):
        cases = [(0.25, 100, 3, 1.), (0.25, 240, 3, 1.),
                 (0.25, 120, 25 / 8, 5.2 / 8), (1.0, 120, 2, 1.)]
        for a, T, g, gamma in cases:
            td = time_domain(a, T, g, gamma, h=.0125)
            fd = cpf.overlaps(a, T, g, gamma)  # primary grid of the script
            for key in ('F', 'Ps', 'n'):
                self.assertLess(abs(td[key] - fd[key]), TOL,
                                '(%s,%s,%s) %s: |%g-%g|' %
                                (a, T, g, key, td[key], fd[key]))
            self.assertLess(abs(td['m'] - fd['m']), TOL)


class MonotonicityTests(unittest.TestCase):
    def test_quartic_derivative_condition_positive(self):
        # Re-derive the sign of d/da of the per-mode loss integrand Q(w):
        #   sign dQ/da = sign( u^2 - B u + C ), u = w^2,
        #   B = 2g^2 - 1/4 + x^2, C = g^4 - x^2/4, x = a_max gamma.
        for a_max in (0.3,):
            for g in cpf.G_VALUES:
                x = a_max
                B = 2 * g * g - .25 + x * x
                C = g ** 4 - x ** 2 / 4
                mn = min(C, C - B * B / 4) if B > 0 else C
                self.assertGreater(mn, 0, (g, mn))
            g, gamma = cpf.LAB
            x = a_max * gamma
            B = 2 * g * g - .25 + x * x
            C = g ** 4 - x ** 2 / 4
            mn = min(C, C - B * B / 4) if B > 0 else C
            self.assertGreater(mn, 0)

    def test_loss_ps_increasing_on_domain(self):
        for g in (2, 3, 6):
            vals = [cpf.loss_ps(a, 120, g, 1.) for a in (0., .05, .1, .2, .3)]
            self.assertEqual(vals, sorted(vals), (g, vals))
            self.assertGreater(vals[-1], vals[0])


class FeasibleIntervalTests(unittest.TestCase):
    def setUp(self):
        self.mono = cpf.monotone_proof(cpf.A_INTERVAL[1])
        self.iv = cpf.loss_intervals()

    def test_proof_holds(self):
        self.assertTrue(all(r['strictly'] for r in self.mono))

    def test_g2_defines_both_interval_ends(self):
        fig = self.iv['fig2c']
        self.assertAlmostEqual(fig[2][0], self.iv['a_lo'], places=9)
        self.assertAlmostEqual(fig[2][1], self.iv['a_hi'], places=9)

    def test_endpoint_equations(self):
        refs = cpf.reference_values()
        a_lo, a_hi = self.iv['a_lo'], self.iv['a_hi']
        self.assertAlmostEqual(cpf.loss_ps(a_lo, 120, 2, 1.),
                               refs['2c', '2'] - cpf.TOL['2c'], delta=1e-12)
        self.assertAlmostEqual(cpf.loss_ps(a_hi, 120, 2, 1.),
                               refs['2c', '2'] + cpf.TOL['2c'], delta=1e-12)

    def test_anchor_meets_all_loss_targets(self):
        refs = cpf.reference_values()
        a = .25
        for g in cpf.G_VALUES:
            self.assertLessEqual(abs(cpf.loss_ps(a, 120, g, 1.) -
                                     refs['2c', str(g)]), cpf.TOL['2c'])
        self.assertLessEqual(abs(cpf.loss_ps(a, 120, cpf.LAB[0], cpf.LAB[1])
                                 / 4 - cpf.PAPER_PE), cpf.TOL['Pe'])

    def test_interval_within_monotone_domain(self):
        self.assertGreater(self.iv['a_lo'], 0.24)
        self.assertLess(self.iv['a_hi'], 0.26)


class LowerBoundTests(unittest.TestCase):
    def setUp(self):
        self.iv = cpf.loss_intervals()
        self.bound = cpf.fidelity_lower_bound(self.iv['a_lo'], self.iv['a_hi'])

    def test_bound_recomputes_from_ingredients(self):
        b = self.bound
        m = cpf.overlaps(.25, 100, 3., 1.)['m']
        band, tail = cpf.band_tail(.2, 100)
        mini = cpf.min_re_on_band(3., 1., self.iv['a_lo'], self.iv['a_hi'], .2)
        s_lo = mini * band - tail
        p_lo = cpf.loss_ps(self.iv['a_lo'], 100, 3., 1.)
        n_lo = s_lo / math.sqrt(band + tail - p_lo)
        f_lo = ((2 - m + n_lo) / 4) ** 2
        self.assertAlmostEqual(f_lo, b['F_lo'], places=12)
        self.assertAlmostEqual(n_lo, b['n_lo'], places=12)

    def test_bound_is_a_true_lower_bound(self):
        for a in (self.iv['a_lo'], .25, self.iv['a_hi']):
            actual = cpf.overlaps(a, 100, 3., 1.)['F']
            self.assertGreaterEqual(actual, self.bound['F_lo'])

    def test_verdict_refutes_with_margin(self):
        self.assertTrue(self.bound['refuted'])
        self.assertGreater(self.bound['F_lo'],
                           self.bound['threshold'] + 5e-4)

    def test_band_inequality(self):
        for a in (.24, .25, .26):
            for w in (0, .1, -.15, .2):
                self.assertGreaterEqual(cpf.transfer(w, 3., 1., a)[0].real,
                                        cpf.min_re_on_band(3., 1., .24, .26, .2))

    def test_outer_segments(self):
        for row in cpf.exclude_large_decay():
            a, b, g = row['lo'], row['hi'] or 1e5, row['g']
            for value in (a, math.sqrt(a*b), b):
                direct = cpf.overlaps(value, 120, g, 1.)['Ps']
                self.assertAlmostEqual(direct, cpf.loss_ps(value, 120, g, 1.), places=12)
                if 'lower' in row:
                    self.assertGreater(direct, row['lower'])
                    self.assertGreater(row['lower'], row['window_upper'])
                else:
                    self.assertLess(direct, row['upper'])
                    self.assertLess(row['upper'], row['window_lower'])


class DeterminismTests(unittest.TestCase):
    def test_finite_bounds(self):
        for a in (0.2408884, .25, .2589881, 1.0):
            for T in cpf.TIMES:
                r = cpf.solve_eval(a, T, 3, 1.)
                self.assertTrue(math.isfinite(r['F']))
                self.assertTrue(math.isfinite(r['Ps']))
                self.assertGreaterEqual(r['F'], 0.)
                self.assertLessEqual(r['F'], 1.)

    def test_run_is_deterministic(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        tmp = Path(folder.name)
        d1, d2 = tmp / 'r1', tmp / 'r2'
        cpf.main(d1 / 'metrics.json')
        cpf.main(d2 / 'metrics.json')
        self.assertEqual((d1 / 'metrics.json').read_bytes(),
                         (d2 / 'metrics.json').read_bytes())
        self.assertEqual((d1 / 'comparison.csv').read_bytes(),
                         (d2 / 'comparison.csv').read_bytes())
        m = json.loads((d1 / 'metrics.json').read_text())
        self.assertFalse(m['paper_reproduced'])
        self.assertTrue(m['fidelity_lower_bound']['refuted'])

    def test_reference_values_complete(self):
        refs = cpf.reference_values()
        self.assertEqual(len(refs), 10)
        self.assertAlmostEqual(refs['2b', '100'], .98709694, places=8)
        self.assertAlmostEqual(refs['2c', '3'], .05409326, places=8)


if __name__ == '__main__':
    unittest.main()
