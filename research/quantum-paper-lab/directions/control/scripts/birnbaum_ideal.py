"""Full red yz spectra, Birnbaum et al., Nature (2005), Supplement Fig. 1."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import statistics

from birnbaum_blockade import operators, stationary, valid
from read_birnbaum_figures import SHA256, curves

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / 'results/birnbaum-ideal-20261215/reference.csv'
LIMITS = {'log10_g2': 4.17899 / (2 * 35.001), 'T': 4.17899 / (2 * 5302.13)}
PARAMETERS = (50., 1., 1.)
models = lru_cache(maxsize=2)(operators)


def write_csv(path, rows):
    with path.open('w', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def data(pdf=None):
    if pdf:
        return [dict(quantity=k, index=i, x=float(x), paper=float(y))
                for k, points in zip(LIMITS, curves(pdf, 2))
                for i, (x, y) in enumerate(points)]
    with REFERENCE.open() as fp:
        return [dict(quantity=r['quantity'], index=int(r['index']),
                     x=float(r['x']), paper=float(r['paper'])) for r in csv.DictReader(fp)]


def solve(x):
    result = {'x': x}
    for n in (3, 4):
        row = stationary(models(n), x, *PARAMETERS)
        result.update({f'n{n}_{k}': v for k, v in row.items()})
    return result


def check(row):
    for n in (3, 4):
        prefix = f'n{n}_'
        current = {k[len(prefix):]: v for k, v in row.items() if k.startswith(prefix)}
        if not valid(current) or current['cutoff'] != n:
            raise ValueError(f"invalid stationary state at {row['x']}, N={n}")
        for value, key in ((current['factorial2']/current['n_z']**2, 'g2'),
                           (current['n_z']/.05, 'transmission')):
            if not math.isclose(value, current[key], rel_tol=1e-13):
                raise ValueError(f'inconsistent {key}')
    return max(abs(row['n3_'+k]/row['n4_'+k]-1) for k in ('n_z', 'factorial2', 'g2'))


def refine_invalid(states):
    """Keep first-pass states intact. Re-solve only the failed linear systems."""
    corrections, checked = [], []
    for raw in states:
        row = raw.copy()
        for n in (3, 4):
            prefix = f'n{n}_'
            values = {k[len(prefix):]: v for k, v in raw.items() if k.startswith(prefix)}
            if not valid(values):
                clean = stationary(models(n), raw['x'], *PARAMETERS, refine=True)
                corrections.append(dict(x=raw['x'], old_hermiticity=values['hermiticity'],
                                        g2_relative_change=clean['g2']/values['g2']-1, **clean))
                row.update({prefix+k: v for k, v in clean.items()})
        check(row)
        checked.append(row)
    return checked, corrections


def compare(points, states):
    by_x = {r['x']: r for r in states}
    if len(states) != len(by_x) or set(by_x) != {p['x'] for p in points}:
        raise ValueError('expected one steady state pair per unique detuning')
    changes = {x: check(r) for x, r in by_x.items()}
    rows = []
    for p in points:
        k, x = p['quantity'], p['x']
        r = by_x[x]
        y = math.log10(r['n4_g2']) if k == 'log10_g2' else r['n4_transmission']
        delta = y - p['paper']
        rows.append(dict(**p, computed=y, delta=delta, limit=LIMITS[k],
                         max_relative_change=changes[x], within=abs(delta) <= LIMITS[k],
                         passed=changes[x] < .01 and abs(delta) <= LIMITS[k]))
    summary = {}
    for k in LIMITS:
        group = [r for r in rows if r['quantity'] == k]
        unique = {(r['x'], r['paper']): r for r in group}
        summary[k] = dict(vertices=len(group), within=sum(r['within'] for r in group),
                          passed=sum(r['passed'] for r in group), unique=len(unique),
                          unique_passed=sum(r['passed'] for r in unique.values()),
                          median_abs_error=statistics.median(abs(r['delta']) for r in group),
                          worst=max(group, key=lambda r: abs(r['delta'])))
    return dict(figure='Nature 436 (2005) Supplement Fig. 1, red yz', pdf_sha256=SHA256,
                g_kappa_gamma_MHz=PARAMETERS, empty_cavity_photons=.05,
                poisson_g2=1, cutoffs=[3, 4], detunings=len(states), curves=summary,
                max_relative_change=max(changes.values()),
                unconverged=[x for x, v in changes.items() if v >= .01],
                max_residual=max(r[f'n{n}_residual'] for r in states for n in (3, 4)),
                paper_reproduced=False), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path, help='extract original vertices instead of using reference.csv')
    parser.add_argument('--output', type=Path, required=True, help='metrics.json')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--states', type=Path, help='recompute comparison only from archived states.csv')
    args = parser.parse_args()
    dest = args.output.parent
    dest.mkdir(exist_ok=True, parents=True)
    points = data(args.pdf)
    write_csv(dest/'reference.csv', points)
    if args.states:
        with args.states.open() as fp:
            states = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fp)]
    else:
        states = []
        with ProcessPoolExecutor(args.workers) as pool, (dest/'states.csv').open('w', newline='') as fp:
            for row in pool.map(solve, sorted({p['x'] for p in points})):
                if not states:
                    writer = csv.DictWriter(fp, fieldnames=list(row), lineterminator='\n')
                    writer.writeheader()
                writer.writerow(row)
                fp.flush()
                states.append(row)
    checked, corrections = refine_invalid(states)
    metrics, rows = compare(points, checked)
    metrics['refinements'] = corrections
    metrics['max_hermiticity'] = max(r[f'n{n}_hermiticity'] for r in checked for n in (3, 4))
    metrics['reference_sha256'] = hashlib.sha256((dest/'reference.csv').read_bytes()).hexdigest()
    write_csv(dest/'comparison.csv', rows)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
