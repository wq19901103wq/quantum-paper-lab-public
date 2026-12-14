"""Duan--Kimble photonic CPF: can one attenuation reproduce all three panels?

Run (from research/quantum-paper-lab/directions/control):
    python3 -B scripts/cpf_joint.py --output results/cpf-joint-20261215/metrics.json

Python 3 standard library only; deterministic (no randomness, no selection).

Question and primary metric
---------------------------
Paper: Duan & Kimble, PRL 92, 127902 (quant-ph/0309187v1), Eq. (1)-(5), Fig. 2.
The three panel targets that must be reproduced with ONE common attenuation a>0:

  Fig. 2b  shape fidelity F(T) at T in (100,120,150,180,240), g=3, gamma_s=1,
           tolerance 6e-4; F = ((2 - m_T + n_T)/4)^2.
  Fig. 2c  spontaneous-emission loss P_s(T=120, g) at g in 2..6, tolerance 4e-3,
           P_s = int 2 a gamma_s |B|^2 dt.
  Text    average single-atom-photon leakage P_e = P_s/4 at (g,gamma_s) =
           (25/8, 5.2/8), paper approximately 0.8 %, tolerance 1e-3.

Baseline: the digitized Fig. 2b/2c points in
results/kimble-crosscheck-20261214/original.csv (see the README there) and the
Pe=0.008 text value.  Model and tolerances are carried over unchanged from
PHOTONIC_CPF_COMPARISON.md and CPF_MODES_COMPARISON.md.

Model (kappa=1, Delta=0), field/atomic amplitudes
    c' = -c/2 - g B - f,     B' = g c - a gamma_s B,     r = f + c,
with f(t) proportional to exp[-(t-T/2)^2/(T/5)^2] on [0,T], unit norm.
m_T is the empty-cavity branch overlap (g=0, independent of a), n_T the
coupled-branch overlap (g, a gamma_s).  In the frequency domain the resonant
transfer is
    D(w) = (1/2 + iw)(a gamma_s + iw) + g^2,
    R = 1 - (a gamma_s + iw)/D,   E = i g / D,   with |R|^2 + 2 a gamma_s |E|^2=1.

The diagnostic searches a>0. First exclude large a with two loss windows,
then use monotonicity on [0, 0.3]. Bound F on an outward-rounded interval
that contains every remaining a, using spectral weights of the stated DFT.
"""
import argparse
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

if __package__:
    from .cpf_spectrum import spectrum, transfer
else:
    from cpf_spectrum import spectrum, transfer

BASE = Path(__file__).resolve().parents[1]
REFERENCE = BASE / 'results/kimble-crosscheck-20261214/original.csv'
TIMES = (100, 120, 150, 180, 240)
G_VALUES = range(2, 7)
LAB = (25 / 8, 5.2 / 8)          # (g, gamma_s) of the experimental estimate
PAPER_PE = 0.008                 # paper-text average leakage (0.8 %)
TOL = {'2b': 6e-4, '2c': 4e-3, 'Pe': 1e-3}
A_INTERVAL = (0.0, 0.3)          # domain where the monotonicity proof holds
BISECT_ITERS = 60

def empty_and_coupled(a, T, g, gamma, samples=4096, padding=8, cutoff=32.):
    """Return dict of spectral sums for the empty and coupled branches."""
    out = dict(mass=0., n0=0., s0=0., n1=0., s1=0., loss=0.)
    for w, weight in spectrum(T, samples, padding):
        if abs(w) > cutoff:
            continue
        r0, _ = transfer(w, 0, gamma, a)
        r1, e = transfer(w, g, gamma, a)
        out['mass'] += weight
        out['n0'] += weight * abs(r0) ** 2
        out['s0'] += weight * r0.real
        out['n1'] += weight * abs(r1) ** 2
        out['s1'] += weight * r1.real
        out['loss'] += weight * 2 * a * gamma * abs(e) ** 2
    return out


def overlaps(a, T, g, gamma, **kw):
    """m (empty), n (coupled), Ps, and F for one parameter row."""
    parts = empty_and_coupled(a, T, g, gamma, **kw)
    m = parts['s0'] / math.sqrt(parts['n0'])
    n = parts['s1'] / math.sqrt(parts['n1'])
    return dict(m=m, n=n, Ps=parts['loss'], F=((2 - m + n) / 4) ** 2,
                parts=parts)


def solve_eval(a, T, g, gamma, **kw):
    row = overlaps(a, T, g, gamma, **kw)
    return dict(a=a, T=T, g=g, gamma=gamma, F=row['F'], Ps=row['Ps'],
                m=row['m'], n=row['n'])


@lru_cache(maxsize=32)
def loss_kernel(T, g, samples=4096, padding=8, cutoff=32.):
    # |D|^2 = (g^2-w^2)^2 + w^2/4 + g^2 x + (w^2+1/4) x^2
    return tuple((2 * g*g * weight, (g*g-w*w)**2 + w*w/4, w*w+.25)
                 for w, weight in spectrum(T, samples, padding) if abs(w) <= cutoff)


def loss_ps(a, T, g, gamma, **kw):
    x = a * gamma
    return math.fsum(v*x / (c + x*(g*g + b*x)) for v, c, b in loss_kernel(T, g, **kw))


# --- monotonicity proof of P_s in a (analytic derivative sign) -------------

def monotone_proof(a_max):
    """Check d/da P_s >= 0 for all a in [0, a_max], all w in R, g>=2.

    With x = a gamma, Q(w) = g^2 x / |D|^2 and
        sign(dQ/da) = sign( u^2 - B u + C ),   u = w^2,
        B = 2 g^2 - 1/4 + x^2,   C = g^4 - x^2/4.
    The quadratic is >=0 for all u>=0 iff it is >=0 at u=B/2 and at u=0.
    """
    rows = []
    for g in G_VALUES:
        rows.append(_mono_row(g, 1., a_max))
    rows.append(_mono_row(LAB[0], LAB[1], a_max))
    return rows


def _mono_row(g, gamma, a_max):
    x = a_max * gamma
    B = 2 * g * g - .25 + x * x
    C = g ** 4 - x ** 2 / 4
    value = C - B * B / 4 if B > 0 else C
    return dict(g=g, gamma=gamma, x=x, B=B, C=C, min_value=value,
                strictly=value > 0., bound_a_max=a_max)


# --- bisection on strictly monotone loss curves ----------------------------

def bisect(target, lo, hi, f, iters=BISECT_ITERS):
    for _ in range(iters):
        mid = (lo + hi) / 2
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@lru_cache(maxsize=2)
def loss_intervals(**kw):
    """Return a_lo/a_hi for Fig.2c and for P_e, and the joint interval."""
    refs = reference_values()
    fig2c = {}
    for g in G_VALUES:
        paper = refs['2c', str(g)]
        fig2c[g] = (
            bisect(paper - TOL['2c'], A_INTERVAL[0], A_INTERVAL[1],
                   lambda a: loss_ps(a, 120, g, 1., **kw)),
            bisect(paper + TOL['2c'], A_INTERVAL[0], A_INTERVAL[1],
                   lambda a: loss_ps(a, 120, g, 1., **kw)))
    pe_lo = bisect(PAPER_PE - TOL['Pe'], A_INTERVAL[0], A_INTERVAL[1],
                   lambda a: loss_ps(a, 120, LAB[0], LAB[1], **kw) / 4)
    pe_hi = bisect(PAPER_PE + TOL['Pe'], A_INTERVAL[0], A_INTERVAL[1],
                   lambda a: loss_ps(a, 120, LAB[0], LAB[1], **kw) / 4)
    a_2c_lo = max(v[0] for v in fig2c.values())
    a_2c_hi = min(v[1] for v in fig2c.values())
    a_lo = max(a_2c_lo, pe_lo)
    a_hi = min(a_2c_hi, pe_hi)
    return dict(fig2c=fig2c, pe=(pe_lo, pe_hi), a_2c=(a_2c_lo, a_2c_hi),
                a_lo=a_lo, a_hi=a_hi)


# --- strict lower bound on F(T=100) for a in [a_lo, a_hi] ------------------

def band_tail(Omega, T, samples=4096, padding=8, cutoff=32.):
    """Band and tail spectral mass for |w| <= Omega."""
    band = tail = 0.
    for w, weight in spectrum(T, samples, padding):
        if abs(w) > cutoff:
            continue
        if abs(w) <= Omega:
            band += weight
        else:
            tail += weight
    return band, tail


def exclude_large_decay(**kw):
    """Bound losses on the rest of the positive axis, outside monotonicity."""
    refs = reference_values()
    omega = .2
    mass, _ = band_tail(omega, 120, **kw)
    segments = []
    for lo, hi, g in ((.3, 100., 2), (100., 1000., 6)):
        # Lower bound for each mode in the band. Its reciprocal is convex
        # (constant + c/a + b*a), hence maximal at an endpoint.
        def lower(a):
            return 2*a*g*g / ((g*g+a/2)**2 + omega**2 * (a+.5)**2)
        floor = mass * min(lower(lo), lower(hi))
        ceiling = refs['2c', str(g)] + TOL['2c']
        if floor <= ceiling:
            raise ArithmeticError('loss window not excluded')
        segments.append(dict(lo=lo, hi=hi, g=g, lower=floor, window_upper=ceiling))
    # |D| >= |a+iw|/2 since Re(1/2+iw+g^2/(a+iw)) >= 1/2.
    # Bound the total mass with the actual quadrature weights.
    total = math.fsum(v for _, v in spectrum(120, kw.get('samples', 4096),
                                             kw.get('padding', 8)))
    upper = 8 * 2**2 * total / 1000
    floor = refs['2c', '2'] - TOL['2c']
    if upper >= floor:
        raise ArithmeticError('large-a tail not excluded')
    segments.append(dict(lo=1000., hi=None, g=2, upper=upper, window_lower=floor))
    return segments


def min_re_on_band(g, gamma, a_lo, a_hi, Omega):
    """Conservative lower bound, with x=a*gamma and u=w^2.
    Re R = 1 - (g^2*x + (x^2+u)/2) / |D|^2. Bound numerator
    above and |D|^2 below independently throughout the whole box.
    """
    xmax = gamma * a_hi
    dmin = g*g + gamma*a_lo/2 - Omega**2
    if dmin <= 0:
        raise ValueError('band too wide')
    numerator = g*g*xmax + (xmax*xmax + Omega**2)/2
    return 1 - numerator / dmin**2


def fidelity_lower_bound(a_lo, a_hi, Omega=.2, T=100, g=3., gamma=1., **kw):
    """Strict lower bound on F(a,T) for all a in [a_lo,a_hi].

    n = s / sqrt(mass - P_s) with s = sum w Re R.  Lower bound uses
      s >= min(Re R on band)*M_band - M_tail   and
      sqrt(1 - P_s) <= sqrt(1 - P_s(a_lo))     (P_s increasing in a).
    """
    m = overlaps(.25, T, g, gamma, **kw)['m']
    band, tail = band_tail(Omega, T, **kw)
    real_bound = min_re_on_band(g, gamma, a_lo, a_hi, Omega)
    s_lo = real_bound * band - tail
    p_lo = loss_ps(a_lo, T, g, gamma, **kw)
    denom_hi = math.sqrt(band + tail - p_lo)
    n_lo = s_lo / denom_hi
    f_lo = ((2 - m + n_lo) / 4) ** 2
    refs = reference_values()
    threshold = refs['2b', str(T)] + TOL['2b']
    return dict(T=T, g=g, gamma=gamma, Omega=Omega, m=m, band=band,
                tail=tail, min_re=real_bound, a_box=(a_lo, a_hi), s_lo=s_lo, p_lo=p_lo,
                denom_hi=denom_hi, n_lo=n_lo, F_lo=f_lo, threshold=threshold,
                refuted=f_lo > threshold, margin=f_lo - threshold)


def fidelity_upper_bounds(**kw):
    """Cauchy upper bound F(a,T) <= ((3 - m_T)/4)^2 (n <= 1)."""
    out = {}
    for T in TIMES:
        m = overlaps(.25, T, 3, 1., **kw)['m']
        out[T] = dict(m=m, F_max=((3 - m) / 4) ** 2)
    return out


# --- figure values and comparison table ------------------------------------

def reference_values():
    data = REFERENCE.read_bytes()
    refs = {}
    for line in data.decode().splitlines():
        if line.startswith('figure'):
            continue
        fig, series, x, paper = line.split(',')
        if fig in ('2b', '2c'):
            refs[fig, x] = float(paper)
    expected = ({( '2b', str(T)) for T in TIMES} |
                {('2c', str(g)) for g in G_VALUES})
    if refs.keys() != expected or not all(math.isfinite(v) for v in refs.values()):
        raise ValueError('unexpected reference grid in original.csv')
    return refs


def comparison_rows(refs, a_lo, a_hi, **kw):
    rows = []
    for a in (1., .5, .25, a_lo, a_hi):
        for T in TIMES:
            r = solve_eval(a, T, 3, 1., **kw)
            paper = refs['2b', str(T)]
            rows.append(dict(figure='2b', x=T, a=a, condition='F',
                             paper=paper, value=r['F'], delta=r['F'] - paper,
                             tolerance=TOL['2b'],
                             within=abs(r['F'] - paper) <= TOL['2b']))
        for g in G_VALUES:
            r = solve_eval(a, 120, g, 1., **kw)
            paper = refs['2c', str(g)]
            rows.append(dict(figure='2c', x=g, a=a, condition='Ps',
                             paper=paper, value=r['Ps'], delta=r['Ps'] - paper,
                             tolerance=TOL['2c'],
                             within=abs(r['Ps'] - paper) <= TOL['2c']))
        pe = loss_ps(a, 120, LAB[0], LAB[1], **kw) / 4
        rows.append(dict(figure='text', x='lab', a=a, condition='Pe',
                         paper=PAPER_PE, value=pe, delta=pe - PAPER_PE,
                         tolerance=TOL['Pe'],
                         within=abs(pe - PAPER_PE) <= TOL['Pe']))
    return rows


def main(output):
    refs = reference_values()
    mono = monotone_proof(A_INTERVAL[1])
    if not all(r['strictly'] for r in mono):
        raise ArithmeticError('monotonicity proof failed: %r' % mono)

    intervals = loss_intervals()
    a_lo, a_hi = intervals['a_lo'], intervals['a_hi']
    if not (A_INTERVAL[0] < a_lo < .25 < a_hi < A_INTERVAL[1]):
        raise ArithmeticError('unexpected feasible interval')

    large_a = exclude_large_decay()
    if not (.24 < a_lo and a_hi < .26):
        raise ArithmeticError('loss interval outside bounding box')
    bound = fidelity_lower_bound(.24, .26)
    if not bound['refuted']:
        raise ArithmeticError('fidelity lower bound does not refute')
    cauchy = fidelity_upper_bounds()

    # For display, choose the interior samples next to
    # both boundaries. Keep the unshifted estimates in loss_intervals.
    a_lo += 1e-12
    a_hi -= 1e-12
    rows = comparison_rows(refs, a_lo, a_hi)

    # convergence cross-check at a finer grid
    fine = {}
    for a in (1., .5, .25, a_lo, a_hi):
        for T in TIMES:
            coarse = solve_eval(a, T, 3, 1.)
            finer = solve_eval(a, T, 3, 1., samples=8192, padding=8, cutoff=64.)
            for k in ('F', 'Ps'):
                fine[k] = max(fine.get(k, 0.), abs(coarse[k] - finer[k]))
        for g in G_VALUES:
            diff = abs(loss_ps(a, 120, g, 1.) -
                       loss_ps(a, 120, g, 1., samples=8192, padding=8, cutoff=64.))
            fine['Ps'] = max(fine['Ps'], diff)
        pe_c = loss_ps(a, 120, LAB[0], LAB[1])
        pe_f = loss_ps(a, 120, LAB[0], LAB[1], samples=8192, padding=8,
                       cutoff=64.)
        fine['Pe'] = max(fine.get('Pe', 0.), abs(pe_c - pe_f) / 4)
    if max(fine.values()) > 1e-6:
        raise ArithmeticError(('convergence failed', fine))

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    counts = {}
    for a in (1., .5, .25, a_lo, a_hi):
        counts['%.12g' % a] = {cond: sum(r['within'] for r in rows
                                         if r['a'] == a and r['condition'] == cond)
                               for cond in ('F', 'Ps', 'Pe')}
    result = dict(source='quant-ph/0309187v1 #page=3', paper_reproduced=False,
                  main_a=1., diagnostic_a=[.5, .25, a_lo, a_hi],
                  excluded_large_decay=large_a,
                  primary_grid=dict(samples=4096, padding=8, cutoff=32),
                  fine_grid=dict(samples=8192, padding=8, cutoff=64),
                  tolerances=TOL,
                  reference_sha256=hashlib.sha256(
                      REFERENCE.read_bytes()).hexdigest(),
                  loss_feasible_intervals=intervals,
                  monotonicity_proof=mono,
                  fidelity_lower_bound=bound, fidelity_cauchy_upper=cauchy,
                  max_fine_differences=fine, counts=counts, rows=rows)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: result[k] for k in
                      ('loss_feasible_intervals', 'fidelity_lower_bound',
                       'counts', 'max_fine_differences')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True,
                        help='metrics.json inside the result directory')
    main(parser.parse_args().output)
