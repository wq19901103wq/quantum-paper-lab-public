"""Fig.16 lower solid composite curves; Python 3.11 standard library."""
import argparse
import cmath
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SELECTED = {3: 17, 4: 17, 5: 29}
DEFAULT_REFERENCE = ROOT / 'results/robust-lower-20261215/reference.csv'
TOP = ROOT / 'results/robust-response-20261215/figure16.csv'


def mul(a, b):
    return tuple(sum(a[2*i+k]*b[2*k+j] for k in range(2))
                 for i in range(2) for j in range(2))


def propagate(parameters, mhz):
    if (len(parameters) < 2 or len(parameters) % 2 or
            not all(math.isfinite(v) for v in parameters) or not math.isfinite(mhz)):
        raise ValueError('finite amplitude/phase pairs required')
    n = len(parameters)//2
    d = .06*mhz
    dt = 2*math.pi/n
    u = (1, 0, 0, 1)
    for a, phase in zip(parameters[:n], parameters[n:]):
        r = math.hypot(a, d)
        angle = r*dt/2
        scale = math.sin(angle)/r if r else dt/2
        c = math.cos(angle)
        h = a*cmath.exp(-1j*phase)
        segment = (c+1j*scale*d, -1j*scale*h,
                   -1j*scale*h.conjugate(), c-1j*scale*d)
        u = mul(segment, u)
    z = (cmath.exp(-1j*d*math.pi/2), 0, 0, cmath.exp(1j*d*math.pi/2))
    return mul(z, mul(u, z))


def maximum_transfer(u):
    # U Z(beta) U: transition amplitude A exp(-i beta/2)+B exp(i beta/2).
    a, b = u[2]*u[0], u[3]*u[2]
    return (abs(a)+abs(b))**2


def read_reference(path):
    with Path(path).open(newline='') as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['scheme', 'MHz', 'low', 'high']:
            raise ValueError('reference columns must be scheme,MHz,low,high')
        result = {}
        for row in reader:
            if None in row or any(v is None for v in row.values()):
                raise ValueError('malformed reference row')
            n, f = int(row['scheme']), int(row['MHz'])
            key = (n, f)
            if n not in SELECTED or not -22 <= f <= 49 or key in result:
                raise ValueError('duplicate or out-of-grid reference')
            lo, hi = row['low'].strip(), row['high'].strip()
            if bool(lo) != bool(hi):
                raise ValueError('both bounds must be blank or present')
            bounds = None if not lo else (float(lo), float(hi))
            if bounds and not (.947 <= bounds[0] <= bounds[1] <= 1.003):
                raise ValueError('reference bounds outside visible probability range')
            result[key] = bounds
    if set(result) != {(n, f) for n in SELECTED for f in range(-22, 50)}:
        raise ValueError('reference requires all 216 grid rows')
    return result


def inferred(c0, cz, tolerance):
    lo = sum(max(0, abs(v)-tolerance)**2 for v in (c0, cz))
    hi = min(1, sum((abs(v)+tolerance)**2 for v in (c0, cz)))
    if lo > hi:
        raise ValueError('upper component box incompatible with SU(2)')
    fun = lambda s: 4*s*(1-s)
    return min(fun(lo), fun(hi)), 1. if lo <= .5 <= hi else max(fun(lo), fun(hi))


def calculate(output, reference=DEFAULT_REFERENCE):
    # Missing formal input is an error: never silently substitute a fixture.
    ref = read_reference(reference)
    sources = [Path(reference), TOP]
    with TOP.open(newline='') as stream:
        top_rows = list(csv.DictReader(stream))
    top = {}
    for r in top_rows:
        if r['scheme'] in ('3', '4', '5'):
            key = (int(r['scheme']), r['component'], int(r['MHz']))
            if key in top:
                raise ValueError('duplicate upper point')
            top[key] = r
    rows, summaries = [], {}
    cross_max = 0.
    for n, seed in SELECTED.items():
        path = ROOT / f'results/robust-composite-20261102/search-n{n}-seed{seed}.json'
        sources.append(path)
        saved = json.loads(path.read_text())
        params = saved['parameters']
        if saved['n'] != n or saved['seed'] != seed or len(params) != 2*n:
            raise ValueError('archive selection mismatch')
        group = []
        for f in range(-22, 50):
            u = propagate(params, f)
            p = maximum_transfer(u)
            a, b = (top[n, c, f] for c in ('c0', 'cz'))
            if int(a['seed']) != seed or int(b['seed']) != seed:
                raise ValueError('upper selection mismatch')
            c0, cz = float(a['computed']), float(b['computed'])
            archived = 4*(c0*c0+cz*cz)*(1-c0*c0-cz*cz)
            cross_max = max(cross_max, abs(p-archived))
            bounds = ref[n, f]
            paper_s = float(a['paper'])**2+float(b['paper'])**2
            paper = 4*paper_s*(1-paper_s)
            il, ih = inferred(float(a['paper']), float(b['paper']), float(a['half_width']))
            low, high = bounds if bounds else (None, None)
            center = (low+high)/2 if bounds else None
            row = dict(scheme=n, seed=seed, MHz=f, local=p, low=low, high=high,
                       center=center, delta=p-center if bounds else None,
                       within=low <= p <= high if bounds else None,
                       archived_local=archived, upper_paper_inferred=paper,
                       upper_inferred_low=il, upper_inferred_high=ih,
                       upper_lower_compatible=max(il, low) <= min(ih, high) if bounds else None)
            rows.append(row)
            group.append(row)
        visible = [r for r in group if r['center'] is not None]
        errors = [abs(r['delta']) for r in visible]
        summaries[str(n)] = dict(seed=seed, readable=len(visible),
            within=sum(r['within'] for r in visible),
            mae=sum(errors)/len(errors) if errors else None,
            max_abs_difference=max(errors) if errors else None,
            zero=next(r for r in group if r['MHz'] == 0),
            upper_lower_compatible=sum(r['upper_lower_compatible'] for r in visible))
    if cross_max > 1e-12:
        raise ValueError('matrix propagation disagrees with archived upper components')
    metrics = dict(paper='doi:10.1103/4zzl-qbsf', paper_reproduced=False,
                   scope='Fig16 lower visible solid rectangular composite pulses only',
                   reference_role='Vertical extent of each solid stroke in the lower panel. See read_robust_lower.py for the published PDF.',
                   selected_seeds=SELECTED, archive_cross_max_abs=cross_max,
                   sources_sha256={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else p.name:
                       hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
                   summary=summaries, points=rows)
    output = Path(output)
    if output.resolve() == (output.parent/'comparison.csv').resolve():
        raise ValueError('output conflicts with comparison.csv')
    output.parent.mkdir(parents=True, exist_ok=True)
    with (output.parent/'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    output.write_text(json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False)+'\n')
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference', type=Path, default=DEFAULT_REFERENCE)
    args = parser.parse_args()
    try:
        m = calculate(args.output, args.reference)
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f'error: {error}\n')
    print(json.dumps(dict(paper_reproduced=False, summary=m['summary'],
                          archive_cross_max_abs=m['archive_cross_max_abs']), sort_keys=True))


if __name__ == '__main__':
    main()
