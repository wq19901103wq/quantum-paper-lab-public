"""Offline Fig.12a,b four-state solid lines, quant-ph/0309133v2 Eqs.1--6.

Resonant f=1; gamma/(2pi)=2.6 MHz; H/gamma couplings sqrt(I3),
sqrt(I4), (16/2.6)*sqrt(n+1). D[L]=2LrhoL†-{L†L,rho}.
Both panels use the same four-state prediction; no experimental scatter.
Fig.12c-f and Figs.13/14 require multilevel models and are not covered.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import boozer_laser as laser

FULL_SCALE = .005*(7358.515625-6009.492188)/(7152.5-6009.492188)
TOLERANCE = .02*FULL_SCALE
CHANNELS = {'body_e4_g3': (0, 3), 'caption_e3_g4': (1, 2)}


def rates(channel, suppression=.07):
    if channel not in CHANNELS or not math.isfinite(suppression) or not 0 <= suppression <= 1:
        raise ValueError('Invalid channel or suppression')
    return tuple((t, s, r*(suppression if (t, s) == CHANNELS[channel] else 1))
                 for t, s, r in laser.RATES)


def quantum(i3, *, i4=13., channel='body_e4_g3', suppression=.07,
            kappa_mhz=4.2, nmax=8):
    """Return n itself and diagnostics; nmax is the inclusive cutoff."""
    if any(not math.isfinite(v) or v < 0 for v in (i3, i4)):
        raise ValueError('Require finite nonnegative intensities')
    if not math.isfinite(kappa_mhz) or kappa_mhz <= 0 or type(nmax) is not int or nmax < 2:
        raise ValueError('Require positive kappa and integer nmax>=2')
    branching = rates(channel, suppression)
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
        for kappa in (4.2, 4.0):
            for panel, x, paper in reference:
                key = channel, kappa, x
                if key not in cache:
                    cache[key] = tuple(quantum(9*x*13/7, channel=channel, kappa_mhz=kappa, nmax=m) for m in (8, 10))
                a, b = cache[key]
                delta = abs(a['n']-b['n'])
                row = dict(channel=channel, kappa_mhz=kappa, panel=panel, x=x, I3=9*x*13/7,
                           paper=paper, local=a['n'], difference=a['n']-paper, tolerance=TOLERANCE,
                           curve_pass=abs(a['n']-paper) <= TOLERANCE, n10=b['n'],
                           convergence_delta=delta, convergence_pass=delta <= 1e-6,
                           physical_pass=physical(a) and physical(b))
                for suffix, state in (('8', a), ('10', b)):
                    row.update({k+'_'+suffix: v for k, v in state.items()})
                row['passed'] = row['curve_pass'] and row['convergence_pass'] and row['physical_pass']
                rows.append(row)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', default='results/boozer-recycling-20261215/reference.csv')
    parser.add_argument('--output', required=True)
    args = parser.parse_args(argv)
    reference = read_reference(args.reference)
    output = Path(args.output)
    comparison = output.parent/'comparison.csv'
    if output.resolve() == comparison.resolve() or Path(args.reference).resolve() in (output.resolve(), comparison.resolve()):
        raise ValueError('Outputs must not overwrite reference or each other')
    rows = compare(reference)
    metrics = dict(paper_reproduced=False, scope='Fig.12a,b four-state solid theory lines only',
                   excluded=['Fig.12c-f', 'Fig.13', 'Fig.14', 'experimental scatter'],
                   reference=str(args.reference), reference_source='host-supplied original solid-line vertices',
                   parameters=dict(I4=13, I3='9*x*13/7', g_mhz=16, gamma_mhz=2.6,
                                   kappa_mhz=[4.2, 4.0], f=1, suppression=.07, cutoffs=[8, 10]),
                   full_scale=FULL_SCALE, tolerance=TOLERANCE, convergence_tolerance=1e-6,
                   selection='all vertices and all four conditions; no training or fitting', comparisons=rows)
    payload = json.dumps(metrics, ensure_ascii=False, allow_nan=False, indent=2)+'\n'
    output.parent.mkdir(parents=True, exist_ok=True)
    with comparison.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    with output.open('w', encoding='utf-8', newline='\n') as stream:
        stream.write(payload)


if __name__ == '__main__':
    main()
