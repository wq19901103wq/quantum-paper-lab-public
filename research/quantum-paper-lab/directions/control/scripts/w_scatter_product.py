#!/usr/bin/env python3
"""Random pure/mixed scatter for Lougovski et al., arXiv:0903.0851v1 (Figs 3-8).

Independent, stdlib-only, fixed-seed reproduction of the random scatter clouds
the paper reports for fully separable (Fig 3), 2+2 (Fig 4) and 1+3 (Figs 5-8)
four-mode models at fixed single-excitation probability q.  The published
extremal families and their fixed-q lower convex hull are reused read-only from
w_state_verification (the sibling script in this directory).

Conventions (paper Eqs 11, 13, 15, 16 and the reported extremal families):

  * Fully separable state:  prod_i (|0> + eps_i |1>)/sqrt(1+|eps_i|^2), with
        p = 1/prod(1+|eps_i|^2),  q = p*sum|eps_i|^2,   r = 1-p-q.    (Eqs 15/16)
    At a fixed target q, complex eps_i are drawn and a single scale lambda solves
    q(lambda) = target on the small (near-vacuum) branch.  The single-photon
    amplitudes are a_i = eps_i*sqrt(p/q).

  * 2+2 / 1+3 states use two excitation blocks.  With gA,gB in [0,1]:
        q = gA + gB - 2 gA gB,  r = gA gB,  p = (1-gA)(1-gB).
    2+2 draws a random two-mode partition and two random 2-dim intra-group
    superpositions; 1+3 draws a random singleton mode and a random 3-dim
    superposition over the remaining triple.

  * Mixtures are binary (two-component) mixtures of pure states with different
    component q_i.  Weights solve  w1 q1 + w2 q2 = q_fig.  The mixed W-projection
    probabilities are the q_i weighted convex combination (Eq 13),
        F_i = (w1 q1 F1_i + w2 q2 F2_i) / q_fig,
    and  Delta = 1 - sum_i F_i^2.  A naive weighted average of the component
    variances is NOT used (it drops the convexity gap of Eq 13).

  * Beyond random mixing, boundary (extremal-family) pure states at different
    q_i are mixed so that the total q equals q_fig, searching for mixtures below
    the fixed-q pure boundary ('below_pure_boundary').  All constructions and
    deviations are reported separately.

Sampling is a local finite draw:  the authors did not publish their sampling
distribution, seed, or sample count, so these numbers are a documented local
check, not a claim to reproduce the exact clouds.  Script prints one JSON
document to stdout and writes no files.

Usage:
    python3 w_scatter_product.py                -> full JSON
    python3 w_scatter_product.py --quiet        -> JSON without representative scatter
    python3 w_scatter_product.py --seed N       -> override seed
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path
from itertools import combinations

sys.path.insert(0, str(Path(__file__).resolve().parent))
import w_state_verification as W  # read-only reuse: boundaries, fixed-q hull

SEED = 20261214
SIGNS = ((1, 1, 1, 1), (1, -1, -1, 1), (1, 1, -1, -1), (1, -1, 1, -1))
MARGIN = 0.02          # |Delta - applicable lower bound| outlier threshold
Q_ERR_TOL = 1e-10      # q accuracy tolerance
N_PURE = 1000
N_MIXED = 1000
SCATTER_MAX = 100

FIGS = {
    3: ('separable', 0.1),
    4: ('2+2', 0.1),
    5: ('1+3', 0.1),
    6: ('1+3', 0.4),
    7: ('1+3', 0.7),
    8: ('1+3', 0.9),
}


def gauss_pair(rng):
    """Two independent standard normal draws (Box-Muller, random refs only)."""
    u = max(1e-300, rng.random())
    v = rng.random()
    mag = math.sqrt(-2.0 * math.log(u))
    return mag * math.cos(2.0 * math.pi * v), mag * math.sin(2.0 * math.pi * v)


def rand_complex(rng):
    re, im = gauss_pair(rng)
    return complex(re, im)


def rand_unit_complex(rng, n):
    v = [rand_complex(rng) for _ in range(n)]
    nrm = math.sqrt(sum(x.real * x.real + x.imag * x.imag for x in v))
    if nrm == 0.0:
        nrm = 1e-300
    return [x / nrm for x in v]


def F_of(a):
    """W-projection probabilities F_i = |<W_i|a>|^2 for a single-photon vector a."""
    out = []
    for row in SIGNS:
        dot = 0.0
        for x, y in zip(row, a):
            dot += x * y
        v = dot / 2.0
        out.append(v.real * v.real + v.imag * v.imag)
    return out


def delta_of(a):
    F = F_of(a)
    return 1.0 - sum(f * f for f in F)


def r_max_for(q, cut):
    """Largest r (multi-excitation probability) reachable by a pure state of the
    model at fixed q on the near-vacuum (small excitation-) branch."""
    if cut == 'separable':
        lo, hi = 0.0, 1 / 3.0
        for _ in range(100):
            mid = (lo + hi) / 2.0
            if 4.0 * mid / (1.0 + mid) ** 4 < q:
                lo = mid
            else:
                hi = mid
        t = (lo + hi) / 2.0
        return 1.0 - q - (1.0 + t) ** -4
    if q <= 0.5:
        return ((1.0 - q) - math.sqrt(1.0 - 2.0 * q)) / 2.0
    return 1.0 - q


def _logq(l, s, S):
    return math.log(l) + math.log(S) - sum(math.log1p(l * x) for x in s)


def _find_peak(s, S):
    lo, hi = 1e-15, 1e14
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    x1 = hi - gr * (hi - lo)
    x2 = lo + gr * (hi - lo)
    f1 = _logq(x1, s, S)
    f2 = _logq(x2, s, S)
    for _ in range(120):
        if f1 < f2:
            lo = x1
            x1 = x2
            f1 = f2
            x2 = lo + gr * (hi - lo)
            f2 = _logq(x2, s, S)
        else:
            hi = x2
            x2 = x1
            f2 = f1
            x1 = hi - gr * (hi - lo)
            f1 = _logq(x1, s, S)
    return (lo + hi) / 2.0


def _q(l, s, S):
    return math.exp(_logq(l, s, S))


def _bisect_small(q_t, s, S, lpeak):
    lo = 1e-18
    hi = lpeak
    for _ in range(110):
        mid = (lo + hi) / 2.0
        if _q(mid, s, S) < q_t:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _bisect_large(q_t, s, S, lpeak, l_hi):
    lo = lpeak
    hi = l_hi
    for _ in range(110):
        mid = (lo + hi) / 2.0
        if _q(mid, s, S) > q_t:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def _solve_separable_lambda(q_t, s):
    """Return (small_branch_lambda, large_branch_lambda_or_None, qpeak)."""
    S = sum(s)
    if S <= 0.0:
        return None
    lpeak = _find_peak(s, S)
    qpeak = _q(lpeak, s, S)
    if qpeak < q_t * (1.0 - 1e-13):
        return None
    lam = _bisect_small(q_t, s, S, lpeak)
    large = None
    l_hi = lpeak * 2.0
    while l_hi < 1e250 and _q(l_hi, s, S) > q_t:
        l_hi *= 2.0
    if l_hi < 1e250 and _q(l_hi, s, S) < q_t:
        large = _bisect_large(q_t, s, S, lpeak, l_hi)
    return lam, large, qpeak


def _state_from_lambda(lam, q_t, z, s):
    S = sum(s)
    p = 1.0 / math.exp(sum(math.log1p(lam * x) for x in s))
    q = lam * S * p
    a = [math.sqrt(lam * p / q) * v for v in z]
    F = F_of(a)
    # Compute the multi-excitation sector without subtracting nearly equal numbers.
    r = p * sum(math.prod(lam*x for x in group)
                for n in (2, 3, 4) for group in combinations(s, n))
    return dict(q=q, r=r, delta=1.0 - sum(f * f for f in F),
                F=F, a=a)


def sample_pure_at_q(rng, q_t, cut):
    """Random pure state of the model at fixed q_t.

    Returns (state_on_figure_branch, large_branch_diagnostic_or_None).
    figure branch keeps r within [0, r_max(q_t,cut)] (local family range, not the digitized interval).
    """
    if cut == 'separable':
        for _ in range(300):
            z = [rand_complex(rng) for _ in range(4)]
            s = [(v.real * v.real + v.imag * v.imag) for v in z]
            sol = _solve_separable_lambda(q_t, s)
            if sol is None:
                continue
            lam, lamL, _ = sol
            st = _state_from_lambda(lam, q_t, z, s)
            large = None
            if lamL is not None:
                stL = _state_from_lambda(lamL, q_t, z, s)
                large = dict(q=stL['q'], r=stL['r'], delta=stL['delta'])
            return st, large
        return None, None

    # 2+2 or 1+3 block model
    rmax = r_max_for(q_t, cut)
    for _ in range(300):
        gA = rng.random()
        den = 1.0 - 2.0 * gA
        if abs(den) < 1e-13:
            continue
        gB = (q_t - gA) / den
        if not (0.0 <= gB <= 1.0):
            continue
        r = gA * gB
        if r > rmax * (1.0 + 1e-9):
            continue
        a = [0j] * 4
        q_ach = gA + gB - 2.0 * gA * gB
        sq = math.sqrt(q_ach)
        if cut == '2+2':
            k = rng.randrange(3)
            pairs = ((0, 1), (0, 2), (0, 3))
            A = pairs[k]
            B = tuple(j for j in range(4) if j not in A)
            uA = rand_unit_complex(rng, 2)
            uB = rand_unit_complex(rng, 2)
            sa = math.sqrt(gA * (1.0 - gB)) / sq
            sb = math.sqrt((1.0 - gA) * gB) / sq
            for idx, m in enumerate(A):
                a[m] = sa * uA[idx]
            for idx, m in enumerate(B):
                a[m] = sb * uB[idx]
        else:  # 1+3
            single = rng.randrange(4)
            triple = [j for j in range(4) if j != single]
            uT = rand_unit_complex(rng, 3)
            a[single] = math.sqrt(gA * (1.0 - gB)) / sq
            sb = math.sqrt((1.0 - gA) * gB) / sq
            for idx, m in enumerate(triple):
                a[m] = sb * uT[idx]
        F = F_of(a)
        dlt = 1.0 - sum(f * f for f in F)
        st = dict(q=gA + gB - 2.0 * gA * gB, r=r, delta=dlt, F=F, a=a,
                  branch=('low_g' if gA <= 0.5 else 'high_g'))
        return st, None
    return None, None


def mix_pair(A, B, q_fig):
    """Binary mixture of two component states with different q so total=q_fig.

    Returns a dictionary with the q_i-weighted projection probabilities; or None
    if the two q values do not straddle q_fig.
    """
    q1, q2 = A['q'], B['q']
    den = q1 - q2
    if den == 0.0:
        return None
    w1 = (q_fig - q2) / den
    if not (0.0 < w1 < 1.0):
        return None
    w2 = 1.0 - w1
    q = w1 * q1 + w2 * q2
    F = [(w1 * q1 * A['F'][i] + w2 * q2 * B['F'][i]) / q for i in range(4)]
    dlt = 1.0 - sum(f * f for f in F)
    return dict(q=q, r=w1 * A['r'] + w2 * B['r'], delta=dlt, F=F, w1=w1, q1=q1, q2=q2)


# --------------------------------------------------------------------------
# boundary (extremal-family) states and the varying-q mixing search
# --------------------------------------------------------------------------

def boundary_separable_amplitudes(q, r):
    p = 1.0 - q - r
    if p <= 0.0:
        return None
    S = q / p

    def f(b):
        return (1.0 + S - 3.0 * b) * (1.0 + b) ** 3 - 1.0 / p

    def root(lo, hi):
        a, b = lo, hi
        fa = f(a)
        for _ in range(65):
            c = (a + b) / 2.0
            if fa * f(c) <= 0.0:
                b = c
            else:
                a, fa = c, f(c)
        return (a + b) / 2.0

    bs = []
    for lo, hi in ((0.0, S / 4.0), (S / 4.0, S / 3.0)):
        if abs(f(lo)) < 1e-13:
            bs.append(lo)
        if f(lo) * f(hi) < 0.0:
            bs.append(root(lo, hi))
        if abs(f(hi)) < 1e-13:
            bs.append(hi)
    if not bs:
        return None
    best = None
    best_a = None
    for b in bs:
        a = [math.sqrt(max(0.0, (S - 3.0 * b) / S))] + [math.sqrt(b / S)] * 3
        d = delta_of(a)
        if best is None or d < best:
            best, best_a = d, a
    return best, best_a


def boundary_block_amplitudes(q, r, cut):
    p = 1.0 - q - r
    if p <= 0.0:
        return None
    d = q * q - 4.0 * p * r
    if d < -1e-13:
        return None
    w = (1.0 - math.sqrt(max(0.0, d)) / q) / 2.0
    if cut == '2+2':
        return [math.sqrt(w / 2.0)] * 2 + [math.sqrt((1.0 - w) / 2.0)] * 2
    return [math.sqrt(w)] + [math.sqrt((1.0 - w) / 3.0)] * 3


def boundary_catalog(cut, q_fig):
    cat = []
    if cut == 'separable':
        qgrid = [i * 0.01 for i in range(1, 42)]   # 0.01 .. 0.41
    else:
        qgrid = [i * 0.02 for i in range(1, 48)]   # 0.02 .. 0.94
    NR = 20
    for qt in qgrid:
        rmax = r_max_for(qt, cut)
        if rmax is None or rmax <= 0.0:
            continue
        for i in range(NR + 1):
            r = rmax * i / NR
            if cut == 'separable':
                res = boundary_separable_amplitudes(qt, r)
                if res is None:
                    continue
                a = res[1]
            else:
                a = boundary_block_amplitudes(qt, r, cut)
                if a is None:
                    continue
            F = F_of(a)
            dlt = 1.0 - sum(f * f for f in F)
            if dlt < -1e-12 or dlt > 1.0 + 1e-12:
                continue
            cat.append(dict(q=qt, r=r, delta=dlt, F=F))
    return cat


def _interp(x, pts):
    if not pts:
        return None
    if x < pts[0][0] - 1e-12 or x > pts[-1][0] + 1e-12:
        return None
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if x0 - 1e-12 <= x <= x1 + 1e-12:
            if x1 == x0:
                return y0
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]


def boundary_mixing_search(q_fig, cut):
    cat = boundary_catalog(cut, q_fig)
    lows = [s for s in cat if s['q'] < q_fig - 1e-12]
    highs = [s for s in cat if s['q'] > q_fig + 1e-12]
    rmax = r_max_for(q_fig, cut)
    pure = W.curve(q_fig, cut)
    pure_pts = [(x['r'], x['delta']) for x in pure]
    hull = W.hull(pure_pts)

    best = None
    below_pure = []
    below_hull = []
    n_tested = 0
    for A in lows:
        for B in highs:
            m = mix_pair(A, B, q_fig)
            if m is None:
                continue
            r = m['r']
            if r > rmax + 1e-9:
                continue
            bound = W.value(q_fig, r, cut)
            if bound is None:
                continue
            n_tested += 1
            gap = bound - m['delta']
            if gap > MARGIN:
                below_pure.append(dict(r=r, delta=m['delta'], bound=bound,
                                       gap=gap, w1=m['w1'], q1=A['q'], q2=B['q'],
                                       r1=A['r'], r2=B['r'], d1=A['delta'],
                                       d2=B['delta']))
            if best is None or gap > best['gap']:
                best = dict(r=r, delta=m['delta'], bound=bound, gap=gap,
                            w1=m['w1'], q1=A['q'], q2=B['q'],
                            r1=A['r'], r2=B['r'], d1=A['delta'], d2=B['delta'])
            hullv = _interp(r, hull)
            if hullv is not None and m['delta'] < hullv - MARGIN:
                below_hull.append(dict(r=r, delta=m['delta'], hull=hullv,
                                       gap=hullv - m['delta'], w1=m['w1'],
                                       q1=A['q'], q2=B['q'],
                                       r1=A['r'], r2=B['r'], d1=A['delta'],
                                       d2=B['delta']))
    below_pure.sort(key=lambda x: -x['gap'])
    below_hull.sort(key=lambda x: -x['gap'])
    return dict(q=q_fig, catalog_size=len(cat), pairs_evaluated=n_tested,
                rmax=rmax, best=best,
                any_below_pure_boundary=len(below_pure) > 0,
                below_pure_count=len(below_pure),
                below_pure_examples=below_pure,
                any_below_fixed_q_hull=len(below_hull) > 0,
                below_hull_count=len(below_hull),
                below_hull_examples=below_hull,
                construction_note=(
                    'binary mixtures of extremal-family pure states with '
                    'different q_i; weights solve w1*q1+w2*q2=q_fig; every '
                    'example is a physical state of the model at total q=q_fig '
                    'with r in the fixed-q domain.  "gap" is the fixed-q pure '
                    'boundary (resp. fixed-q lower convex hull) minus the '
                    'mixture Delta.  Positive gap = mixture below the '
                    'fixed-q candidate curve, including its rising continuation.'))


# --------------------------------------------------------------------------
# figure sampling
# --------------------------------------------------------------------------

def _summary_stats(rows):
    qerr = max(abs(s['q'] - FIGS[s['fig']][1]) for s in rows) if rows else 0.0
    return dict(count=len(rows),
                r_min=min(s['r'] for s in rows) if rows else None,
                r_max=max(s['r'] for s in rows) if rows else None,
                delta_min=min(s['delta'] for s in rows) if rows else None,
                delta_max=max(s['delta'] for s in rows) if rows else None,
                q_error_max=qerr)


def sample_figure(rng, fig):
    cut, q_fig = FIGS[fig]
    rmax = r_max_for(q_fig, cut)
    pure_curve = W.curve(q_fig, cut)
    hull = W.hull([(x['r'], x['delta']) for x in pure_curve])

    pure_rows = []
    rejects = dict(no_solution=0, out_of_domain=0)
    large_branch = []
    attempts_p = 0
    while len(pure_rows) < N_PURE and attempts_p < 200000:
        attempts_p += 1
        st, large = sample_pure_at_q(rng, q_fig, cut)
        if st is None:
            rejects['no_solution'] += 1
            continue
        if st['r'] > rmax + 1e-9:
            rejects['out_of_domain'] += 1
            continue
        st['fig'] = fig
        pure_rows.append(st)
        if large is not None:
            large_branch.append(large)

    # pure-state outliers vs the fixed-q pure boundary
    pure_oob = []
    pure_below = []
    for s in pure_rows:
        bound = W.value(q_fig, s['r'], cut)
        if bound is None:
            pure_oob.append(dict(r=s['r'], delta=s['delta'], reason='no pure '
                              'boundary at this r (outside family domain)'))
            continue
        if s['delta'] < bound - MARGIN:
            pure_below.append(dict(r=s['r'], delta=s['delta'], bound=bound,
                                   gap=bound - s['delta']))

    # binary mixtures
    mix_rows = []
    rejects_m = dict(component_fail=0, no_straddle=0, out_of_domain=0)
    attempts_m = 0
    hi_cap = 0.5 if cut == 'separable' else 0.95
    while len(mix_rows) < N_MIXED and attempts_m < 400000:
        attempts_m += 1
        qA = rng.uniform(0.005, q_fig)
        qB = rng.uniform(min(q_fig + 0.005, hi_cap), hi_cap) if q_fig < hi_cap \
            else q_fig
        if not (q_fig < qB <= hi_cap):
            rejects_m['no_straddle'] += 1
            continue
        stA, _ = sample_pure_at_q(rng, qA, cut)
        stB, _ = sample_pure_at_q(rng, qB, cut)
        if stA is None or stB is None:
            rejects_m['component_fail'] += 1
            continue
        m = mix_pair(stA, stB, q_fig)
        if m is None:
            rejects_m['no_straddle'] += 1
            continue
        if m['r'] > rmax + 1e-9:
            rejects_m['out_of_domain'] += 1
            continue
        m['fig'] = fig
        # weighted variance sum for the Eq-13 verification report
        m['weighted_variance_sum'] = m['w1'] * stA['q'] * stA['delta'] + \
            (1.0 - m['w1']) * stB['q'] * stB['delta']
        mix_rows.append(m)

    mix_oob = []
    mix_below = []
    eq13_violations = []
    for s in mix_rows:
        hullv = _interp(s['r'], hull)
        if hullv is None:
            mix_oob.append(dict(r=s['r'], delta=s['delta'], reason='r outside '
                              'fixed-q hull domain'))
        elif s['delta'] < hullv - MARGIN:
            mix_below.append(dict(r=s['r'], delta=s['delta'], hull=hullv,
                                  gap=hullv - s['delta']))
        lhs = s['q'] * s['delta']
        rhs = s['weighted_variance_sum']
        if lhs < rhs - 1e-9:
            eq13_violations.append(dict(r=s['r'], lhs=lhs, rhs=rhs))

    scatter = []
    for i in range(0, len(pure_rows), max(1, len(pure_rows) // 50)):
        s = pure_rows[i]
        scatter.append(dict(r=s['r'], delta=s['delta'], cls='pure'))
        if len(scatter) >= SCATTER_MAX:
            break
    for i in range(0, len(mix_rows), max(1, len(mix_rows) // 50)):
        s = mix_rows[i]
        if len(scatter) >= SCATTER_MAX:
            break
        scatter.append(dict(r=s['r'], delta=s['delta'], cls='mixed'))

    return dict(
        q=q_fig, cut=cut, r_max=rmax,
        pure=dict(stats=_summary_stats(pure_rows), attempts=attempts_p,
                  rejects=rejects, out_of_tolerance=pure_below,
                  outside_boundary_domain=pure_oob,
                  large_branch_count=len(large_branch),
                  large_branch_r=(min(x['r'] for x in large_branch),
                                  max(x['r'] for x in large_branch))
                  if large_branch else None),
        mixed=dict(stats=_summary_stats(mix_rows), attempts=attempts_m,
                   rejects=rejects_m, out_of_tolerance=mix_below,
                   outside_hull_domain=mix_oob,
                   eq13_qdelta_less_than_sum_wq_delta=eq13_violations),
        boundary_search=boundary_mixing_search(q_fig, cut),
        scatter=scatter,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--seed', type=int, default=SEED)
    ap.add_argument('--quiet', action='store_true',
                    help='omit representative scatter points')
    args = ap.parse_args()

    rng = random.Random(args.seed)
    figures = {}
    for fig in sorted(FIGS):
        figures[str(fig)] = sample_figure(rng, fig)

    findings = {}
    for fig, v in figures.items():
        e = findings.setdefault(fig, {})
        e['pure_out_of_tolerance'] = len(v['pure']['out_of_tolerance'])
        e['mixed_out_of_tolerance'] = len(v['mixed']['out_of_tolerance'])
        b = v['boundary_search']
        e['varying_q_best_below_pure_boundary_gap'] = None if b['best'] is None \
            else b['best']['gap']
        e['varying_q_below_pure_boundary_count'] = b['below_pure_count']
        e['varying_q_below_fixed_q_lower_hull_count'] = b['below_hull_count']
        e['varying_q_best_mixture'] = b['best']

    out = dict(
        paper='arXiv:0903.0851v1', figures_covered='3-8',
        script='w_scatter_product.py', seed=args.seed,
        stdlib_only=True, external_libs=[],
        model=dict(
            formula_p=dict(p='1/prod(1+|eps_i|^2)'),
            formula_q=dict(q='p*sum|eps_i|^2'),
            formula_r=dict(r='1-p-q'),
            delta=dict(delta='1-sum_i F_i^2', F_i='|<W_i|psi_1>|^2'),
            mixtures=dict(
                method='binary mixtures with different component q_i; '
                       'weights solve w1*q1+w2*q2=q_fig',
                projection='F_i=(w1*q1*F1_i+w2*q2*F2_i)/q_fig '
                           '(Eq 13 q-weighted; NOT naive variance average)')),
        tolerances=dict(q_abs_error_allowed=Q_ERR_TOL,
                        delta_outlier_threshold=MARGIN),
        sampling=dict(
            distributions=dict(
                pure='fixed-q product/superposition states; separable uses '
                     'Eqs 15/16 with complex-gaussian eps_i and a small-branch '
                     'scale solve; 2+2/1+3 use block-excitation gA,gB with '
                     'random internal superpositions',
                mixed='binary mixtures of two independent fixed-q pure states '
                      'with q_i straddling the figure q'),
            seed=args.seed),
        sample_sizes=dict(pure_per_figure=N_PURE, mixed_per_figure=N_MIXED,
                          scatter_points_per_figure_max=SCATTER_MAX),
        findings=findings,
        figures=figures,
        limitations=[
            'Authors did not publish sampling distribution, seed, or sample '
            'count; local finite sampling only.',
            'Fixed-q pure boundary and its lower convex hull are reused from '
            'w_state_verification; not re-derived here.',
            'Compares to the small-branch family candidate for the '
            'pure-state minimum. For Figs 5 and 6 its rising tail is not a mixed-state bound. A random sample going more than '
            '0.02 below that boundary is reported as out-of-tolerance.',
            'Boundary-mixing search enumerates a finite grid of q and r; a '
            'finer grid could find larger or additional gaps.',
            'Sampling distributions are local choices; cloud shape (not exact '
            'position of every point) is the comparison target.',
        ],
    )
    if args.quiet:
        for v in out['figures'].values():
            v.pop('scatter', None)
    print(json.dumps(out, indent=2, allow_nan=False, default=float))


if __name__ == '__main__':
    main()
