"""Outer-wing Poisson-background diagnostic for the Birnbaum red yz spectrum.

The archived ideal comparison (results/birnbaum-ideal-20261215) leaves eight
log10 g2 vertices outside the original half-linewidth on the two outer wings.
This script asks whether one non-negative independent Poisson background b,
added to the transmitted signal, can bring the paper g2 and transmission into
those limits simultaneously.  It only reads the archived steady states and
paper vertices and applies the analytic relations

    g'(b) = 1 + (g - 1) * (n / (n + b))^2
    T'(b) = (n + b) / 0.05

with n = <n_z> from the cutoff-4 steady state, g = the computed g2.  No master
equation is re-solved and the original pass/fail verdict is not changed.
"""
import argparse
import bisect
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IDEAL = ROOT / 'results/birnbaum-ideal-20261215'
LIMITS = {'log10_g2': 4.17899 / (2 * 35.001), 'T': 4.17899 / (2 * 5302.13)}
EMPTY_PHOTONS = 0.05
POISSON_G2 = 1.0


def read_csv(path):
    with Path(path).open() as fp:
        return [dict(row) for row in csv.DictReader(fp)]


def paper_interpolant(rows):
    """Linear interpolant of the paper T curve from the ideal comparison rows."""
    pts = sorted({round(float(r['x']), 15): (float(r['x']), float(r['paper']))
                  for r in rows if r['quantity'] == 'T'}.values())
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]

    def interp(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = bisect.bisect_right(xs, x) - 1
        x0, x1 = xs[i], xs[i + 1]
        return ys[i] + (ys[i + 1] - ys[i]) * (x - x0) / (x1 - x0)

    return interp


def b_from_g2(n, g, target):
    """b >= 0 such that g'(b) == target, or None when unreachable."""
    if g == 1.0:
        return 0.0 if target == 1.0 else None
    ratio = (target - 1.0) / (g - 1.0)
    if ratio <= 0.0:
        return None
    return n / math.sqrt(ratio) - n


def g2_feasible_b(n, g, paper_log, limit):
    """Feasible b interval from the g2 band alone.

    Returns (interval, (band_lo, band_hi)); interval is None when no b >= 0
    brings g'(b) inside the band.  Monotonic direction follows the sign of
    g - 1: for g < 1 (sub-Poisson computed wings) g' increases toward 1.
    """
    band = (10.0 ** (paper_log - limit), 10.0 ** (paper_log + limit))
    g_lo, g_hi = band
    if g < 1.0:
        if g_hi < g or g_lo >= 1.0:            # outside the attainable interval [g,1)
            return None, band
        b_lo = 0.0 if g_lo <= g else b_from_g2(n, g, g_lo)
        b_hi = math.inf if g_hi >= 1.0 else b_from_g2(n, g, g_hi)
    elif g > 1.0:
        if g_lo > g or g_hi <= 1.0:            # outside the attainable interval (1,g]
            return None, band
        b_lo = 0.0 if g_hi >= g else b_from_g2(n, g, g_hi)
        b_hi = math.inf if g_lo <= 1.0 else b_from_g2(n, g, g_lo)
    else:
        if not (g_lo <= 1.0 <= g_hi):
            return None, band
        b_lo, b_hi = 0.0, math.inf
    b_lo = max(0.0, b_lo or 0.0)
    if b_hi is None or b_hi < b_lo:
        return None, band
    return (b_lo, b_hi), band


def t_feasible_b(n, paper_t, limit):
    """Feasible b interval from the transmission band alone, b >= 0."""
    lo = 0.05 * (paper_t - limit) - n
    hi = 0.05 * (paper_t + limit) - n
    lo = max(0.0, lo)
    if hi < 0.0:
        return None
    return (lo, hi)


def direction_allowed(g, band):
    """Whether a non-negative background can reach the g2 band from the
    computed g.  For the sub-Poisson wings a background only raises g2."""
    g_lo, g_hi = band
    if g < 1.0:
        return g_hi >= g and g_lo < 1.0
    if g > 1.0:
        return g_lo <= g and g_hi > 1.0
    return g_lo <= 1.0 <= g_hi


def interval(a, b):
    if a is None or b is None:
        return None
    lo, hi = max(a[0], b[0]), min(a[1], b[1])
    return (lo, hi) if lo <= hi else None


def fin(v):
    return None if v is None or math.isinf(v) else v


def analyze(comparisons, states):
    failed = [r for r in comparisons
              if r['quantity'] == 'log10_g2' and r['passed'] == 'False']
    failed.sort(key=lambda r: (float(r['computed']), float(r['x'])))
    t_interp = paper_interpolant(comparisons)
    records = []
    for r in failed:
        x = float(r['x'])
        s = states[x]
        n = float(s['n4_n_z'])
        g = float(s['n4_g2'])
        f2 = float(s['n4_factorial2'])
        t_comp = float(s['n4_transmission'])
        paper_lg = float(r['paper'])
        limit = LIMITS['log10_g2']
        paper_t = t_interp(x)
        band = (10.0 ** (paper_lg - limit), 10.0 ** (paper_lg + limit))
        bg, _band = g2_feasible_b(n, g, paper_lg, limit)
        bt = t_feasible_b(n, paper_t, LIMITS['T'])
        b = interval(bg, bt)
        allowed = direction_allowed(g, band)
        record = dict(
            quantity='log10_g2', index=int(r['index']), x=x,
            computed_log10_g2=float(r['computed']),
            paper_log10_g2=paper_lg,
            delta_log10_g2=float(r['delta']),
            limit_log10_g2=limit,
            n_z=n, g2_computed=g, g2_from_factorial2=f2 / (n * n),
            t_computed=t_comp, t_from_n=n / EMPTY_PHOTONS,
            paper_t=paper_t, t_limit=LIMITS['T'],
            direction_allowed=allowed,
            b_g2_lo=fin(bg[0]) if bg else None,
            b_g2_hi=fin(bg[1]) if bg else None,
            b_t_lo=fin(bt[0]) if bt else None,
            b_t_hi=fin(bt[1]) if bt else None,
            b_lo=fin(b[0]) if b else None,
            b_hi=fin(b[1]) if b else None,
            feasible=b is not None,
            max_relative_change=float(r['max_relative_change']),
        )
        records.append(record)
    return records


def summarize(records):
    allowed = [r for r in records if r['direction_allowed']]
    feasible = [r for r in records if r['feasible']]
    common_allowed = None
    for r in allowed:
        iv = (r['b_lo'], r['b_hi']) if r['feasible'] else None
        common_allowed = iv if common_allowed is None else interval(common_allowed, iv)
    # A single b for all eight vertices must satisfy every vertex.  Any
    # infeasible or mutually-exclusive vertex makes the intersection empty.
    common_all = None
    for r in records:
        iv = (r['b_lo'], r['b_hi']) if r['feasible'] else None
        if iv is None:
            common_all = None
            break
        common_all = iv if common_all is None else interval(common_all, iv)
    return dict(
        vertex_count=len(records),
        allowed_direction_count=len(allowed),
        feasible_count=len(feasible),
        mutually_exclusive_x=[r['x'] for r in records if not r['direction_allowed']],
        feasible_x=[r['x'] for r in records if r['feasible']],
        common_b_allowed_direction=(
            {'lo': common_allowed[0], 'hi': common_allowed[1]}
            if common_allowed else None),
        common_b_all_vertices=(
            {'lo': common_all[0], 'hi': common_all[1]}
            if common_all else None),
    )


def write_csv(path, records):
    keys = ['quantity', 'index', 'x', 'computed_log10_g2', 'paper_log10_g2',
            'delta_log10_g2', 'limit_log10_g2', 'n_z', 'g2_computed',
            'g2_from_factorial2', 't_computed', 't_from_n', 'paper_t',
            't_limit', 'direction_allowed', 'b_g2_lo', 'b_g2_hi', 'b_t_lo',
            'b_t_hi', 'b_lo', 'b_hi', 'feasible', 'max_relative_change']
    with Path(path).open('w', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=keys, lineterminator='\n')
        w.writeheader()
        for r in records:
            w.writerow({k: r[k] for k in keys})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True,
                    help='metrics.json output path (comparison.csv is written next to it)')
    args = ap.parse_args(argv)
    dest = args.output.parent
    dest.mkdir(parents=True, exist_ok=True)
    comparisons = read_csv(IDEAL / 'comparison.csv')
    states = {float(r['x']): r for r in read_csv(IDEAL / 'states.csv')}
    ideal_metrics = json.loads((IDEAL / 'metrics.json').read_text())
    records = analyze(comparisons, states)
    summary = summarize(records)
    metrics = dict(
        figure='Nature 436 (2005) Supplement Fig. 1, red yz, outer-wing background diagnostic',
        source='results/birnbaum-ideal-20261215',
        model='independent Poisson background b >= 0; '
              "g'=1+(g-1)(n/(n+b))^2; T'=(n+b)/0.05; n=<n_z> cutoff 4",
        limits=LIMITS,
        empty_cavity_photons=EMPTY_PHOTONS,
        poisson_g2=POISSON_G2,
        mechanics=('reads archived comparison.csv/states.csv/metrics.json; '
                   'no master-equation re-solve; original verdict unchanged'),
        **summary,
        per_vertex=records,
        cross_checks=dict(
            paper_reproduced=ideal_metrics.get('paper_reproduced'),
            source_max_relative_change=ideal_metrics.get('max_relative_change'),
        ),
        paper_reproduced=False,
    )
    compare_path = dest / 'comparison.csv'
    write_csv(compare_path, records)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + '\n')
    return metrics


if __name__ == '__main__':
    main()