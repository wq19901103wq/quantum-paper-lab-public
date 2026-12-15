"""Offline Fig.12a,b four-state solid lines, quant-ph/0309133v2 Eqs.1--6.

Continues scripts/boozer_recycling.py.  The prior main model suppressed only
one radiative branch.  This study adds two separate assumptions, listed
explicitly and never replacing multilevel treatments:

  * fixed_total: the suppressed amount is transferred to the other decay
    branch of the same excited level, so the total radiation width of that
    level stays gamma;
  * scale: a common intensity calibration factor applied to both I4 and I3
    (I4=13*s, I3=9*x*13*s/7).  The paper quotes an intensity uncertainty of
    about a factor of two, so only s in {0.5,1,2} are evaluated; no fitting.

Both panels use the same four-state prediction; no experimental scatter.
Resonant f=1; gamma/(2pi)=2.6 MHz; couplings sqrt(I3), sqrt(I4),
(16/2.6)*sqrt(n+1); D[L]=2LrhoLdagger-{Ldagger L,rho}.  Fig.12c-f and
Figs.13/14 require multilevel models and are not covered.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import boozer_laser as laser

FULL_SCALE = .005*(7358.515625-6009.492188)/(7152.5-6009.492188)
TOLERANCE = .02*FULL_SCALE
CHANNELS = {'body_e4_g3': (0, 3), 'caption_e3_g4': (1, 2)}  # (target, source)
BRANCHES = ('suppress_only', 'fixed_total')
SCALES = (0.5, 1.0, 2.0)
KAPPAS = (4.2, 4.0)
OTHER = {(0, 3): (1, 3), (1, 2): (0, 2)}  # other branch, same excited source


def rates(channel, branch, suppression=.07):
    """Return RATES with the selected radiative branch suppressed.

    suppress_only scales only that branch (previous model).  fixed_total
    also adds the removed amount back to the other branch of the same
    excited level, keeping that level's total radiation width at gamma.
    """
    if channel not in CHANNELS or branch not in BRANCHES:
        raise ValueError('Invalid channel or branch')
    if not math.isfinite(suppression) or not 0 <= suppression <= 1:
        raise ValueError('Invalid suppression')
    selected = CHANNELS[channel]
    out = []
    for t, s, r in laser.RATES:
        if (t, s) == selected:
            out.append((t, s, r*suppression))
        elif branch == 'fixed_total' and (t, s) == OTHER[selected]:
            out.append((t, s, r + next(rr for tt, ss, rr in laser.RATES
                                       if (tt, ss) == selected)*(1-suppression)))
        else:
            out.append((t, s, r))
    return tuple(out)


def quantum(i3, *, i4=13., channel='body_e4_g3', branch='suppress_only',
            suppression=.07, kappa_mhz=4.2, nmax=8):
    """Return n itself and diagnostics; nmax is the inclusive cutoff."""
    if any(not math.isfinite(v) or v < 0 for v in (i3, i4)):
        raise ValueError('Require finite nonnegative intensities')
    if not math.isfinite(kappa_mhz) or kappa_mhz <= 0 or type(nmax) is not int or nmax < 2:
        raise ValueError('Require positive kappa and integer nmax>=2')
    branching = rates(channel, branch, suppression)
    d = 4*(nmax+1)
    h = [[0j]*d for _ in range(d)]
    def couple(i, j, v):
        h[i][j] = h[j][i] = v
    for n in range(nmax+1):
        couple(4*n, 4*n+2, math.sqrt(i3))
        couple(4*n+1, 4*n+3, math.sqrt(i4))
        if n < nmax:
            couple(4*n+2, 4*(n+1)+1, (16/2.6)*math.sqrt(n+1))
    kappa = kappa_mhz/2.6
    jumps = [{4*n+s: (4*(n-1)+s, complex(math.sqrt(kappa*n)))
              for n in range(1, nmax+1) for s in range(4)}]
    jumps += [{4*n+s: (4*n+t, complex(math.sqrt(r))) for n in range(nmax+1)}
              for t, s, r in branching]
    charges = [n+int(s in (0, 2)) for n in range(nmax+1) for s in range(4)]
    rho, residual = laser._stationary(h, jumps, charges)
    probs = [rho[i][i].real for i in range(d)]
    pop = [sum(probs[s::4]) for s in range(4)]
    mean = sum((i//4)*p for i, p in enumerate(probs))
    blocks = [[i for i, q in enumerate(charges) if q == c] for c in sorted(set(charges))]
    r43 = next(r for t, s, r in branching if (t, s) == (1, 2))
    r34 = next(r for t, s, r in branching if (t, s) == (0, 3))
    result = dict(zip(laser.LEVELS, pop))
    result.update(n=mean, trace=sum(probs), residual=residual,
                  hermiticity=max(abs(rho[i][j]-rho[j][i].conjugate()) for i in range(d) for j in range(d)),
                  min_eigenvalue=min(laser._minimum_eigenvalue([[rho[i][j] for j in inds] for i in inds]) for inds in blocks),
                  top_probability=sum(probs[-4:]),
                  balance_residual=abs(kappa*mean+r43*pop[2]-r34*pop[3]))
    return result


def read_reference(path):
    with Path(path).open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['panel', 'x', 'paper']:
            raise ValueError('Reference columns must be panel,x,paper')
        rows = []
        for row in reader:
            panel, x, paper = row['panel'], float(row['x']), float(row['paper'])
            if panel not in ('12a', '12b') or not all(map(math.isfinite, (x, paper))) or min(x, paper) < 0:
                raise ValueError('Invalid reference vertex')
            rows.append((panel, x, paper))
    if any(not any(p == panel and x == 0 for p, x, _ in rows) for panel in ('12a', '12b')):
        raise ValueError('Each panel must include x=0')
    return rows


def physical(a):
    return (abs(a['trace']-1) <= 1e-10 and a['min_eigenvalue'] >= -1e-10
            and a['n'] >= -1e-10 and all(a[s] >= -1e-10 for s in laser.LEVELS)
            and max(a[k] for k in ('residual', 'hermiticity', 'balance_residual')) <= 1e-10)


def compare(reference):
    cache, rows = {}, []
    for channel in CHANNELS:
        for branch in BRANCHES:
            for scale in SCALES:
                for kappa in KAPPAS:
                    for panel, x, paper in reference:
                        i3 = scale*9*x*13/7
                        i4 = scale*13
                        key = channel, branch, scale, kappa, x
                        if key not in cache:
                            cache[key] = tuple(quantum(i3, branch=branch, channel=channel,
                                                       i4=i4, kappa_mhz=kappa, nmax=m)
                                               for m in (8, 10))
                        a, b = cache[key]
                        delta = abs(a['n']-b['n'])
                        row = dict(channel=channel, branch=branch, scale=scale,
                                   kappa_mhz=kappa, panel=panel, x=x, I3=i3, I4=i4,
                                   paper=paper, local=a['n'], difference=a['n']-paper,
                                   tolerance=TOLERANCE, curve_pass=abs(a['n']-paper) <= TOLERANCE,
                                   n10=b['n'], convergence_delta=delta,
                                   convergence_pass=delta <= 1e-6,
                                   physical_pass=physical(a) and physical(b))
                        for suffix, state in (('8', a), ('10', b)):
                            row.update({k+'_'+suffix: v for k, v in state.items()})
                        row['passed'] = row['curve_pass'] and row['convergence_pass'] and row['physical_pass']
                        rows.append(row)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', default='results/boozer-recycling-20261215/reference.csv')
    parser.add_argument('--outdir', required=True)
    args = parser.parse_args(argv)
    reference = read_reference(args.reference)
    outdir = Path(args.outdir)
    output = outdir/'metrics.json'
    comparison = outdir/'comparison.csv'
    if Path(args.reference).resolve() in (output.resolve(), comparison.resolve()):
        raise ValueError('Outputs must not overwrite reference')
    rows = compare(reference)
    counts = {}
    for row in rows:
        key = (row['channel'], row['branch'], row['scale'], row['kappa_mhz'])
        counts.setdefault(key, [0, 0])
        counts[key][0] += 1
        counts[key][1] += int(row['passed'])
    metrics = dict(paper_reproduced=False, scope='Fig.12a,b four-state solid theory lines only',
                   excluded=['Fig.12c-f', 'Fig.13', 'Fig.14', 'experimental scatter'],
                   reference=str(args.reference),
                   reference_source='Fig. 12a,b digitized theory curves',
                   parameters=dict(I4=13, I3='9*x*13/7', g_mhz=16, gamma_mhz=2.6,
                                   kappa_mhz=list(KAPPAS), f=1, suppression=.07,
                                   branches=list(BRANCHES), scales=list(SCALES),
                                   cutoffs=[8, 10]),
                   full_scale=FULL_SCALE, tolerance=TOLERANCE, convergence_tolerance=1e-6,
                   counts={f'{k[0]}|{k[1]}|s{k[2]}|k{k[3]}': f'{v[1]}/{v[0]}'
                           for k, v in counts.items()},
                   selection='all vertices; 24 explicit conditions, no training or fitting',
                   comparisons=rows)
    payload = json.dumps(metrics, ensure_ascii=False, allow_nan=False, indent=2)+'\n'
    outdir.mkdir(parents=True, exist_ok=True)
    with comparison.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with output.open('w', encoding='utf-8', newline='\n') as stream:
        stream.write(payload)


if __name__ == '__main__':
    main()
