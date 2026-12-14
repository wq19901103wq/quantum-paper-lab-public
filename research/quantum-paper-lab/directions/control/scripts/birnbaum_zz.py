"""Black dashed zz spectra, Birnbaum et al., Nature (2005), Supplement Fig. 1."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

from read_birnbaum_figures import AXES, SHA256


def stationary(*args, **kwargs):
    from birnbaum_blockade import stationary as implementation
    return implementation(*args, drive_mode='z', **kwargs)


def valid(row):
    from birnbaum_blockade import valid as implementation
    return implementation(row)


@lru_cache(maxsize=2)
def models(n):
    from birnbaum_blockade import operators
    return operators(n)


def validate_groups(groups):
    if [len(g) for g in groups] != [386, 344]:
        raise ValueError('Unexpected vertex counts')
    if [len(set(g)) for g in groups] != [382, 341]:
        raise ValueError('Unexpected seam counts')
    if len({x for g in groups for x, y in g}) != 560:
        raise ValueError('Expected 560 detunings')
    if any(not math.isfinite(v) for g in groups for point in g for v in point):
        raise ValueError('Nonfinite reference')


def extract_svg(svg):
    """Preserve every seam; never interpolate across dashed paths."""
    x0, dx, yg, dg, yt, dt = AXES[2]
    groups, sizes = [[], []], []
    for path in ET.fromstring(svg).iter('{http://www.w3.org/2000/svg}path'):
        if path.get('stroke') != 'rgb(0%, 0%, 0%)' or path.get('stroke-width') != '4.17899':
            continue
        vertices = re.findall(r'[LM]\s+([-+\d.eE]+)[ ,]+([-+\d.eE]+)', path.get('d', ''))
        if len(vertices) <= 9:
            continue
        sizes.append(len(vertices))
        for sx, sy in vertices:
            x, y = (float(sx)-x0)/dx, float(sy)
            groups[0 if y > 3001 else 1].append(
                (x, (y-yg)/dg if y > 3001 else (y-yt)/dt))
    if sizes != [165, 166, 177, 209, 13]:
        raise ValueError(f'Unexpected black path sizes: {sizes}')
    validate_groups(groups)
    return groups


def curves(pdf, page):
    if page != 2:
        raise ValueError('Only supplement page 2 is supported')
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Unexpected supplement SHA256')
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder)/'figure.svg'
        subprocess.run(['pdftocairo', '-svg', '-f', '2', '-l', '2',
                        str(pdf), str(svg)], check=True)
        return extract_svg(svg.read_text(encoding='utf-8'))


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / 'results/birnbaum-zz-20261215/reference.csv'
LIMITS = {'log10_g2': 4.17899 / (2 * 35.001), 'T': 4.17899 / (2 * 5302.13)}
PARAMETERS = (50., 1., 1.)


def write_csv(path, rows):
    if any(isinstance(v, float) and not math.isfinite(v) for r in rows for v in r.values()):
        raise ValueError('Nonfinite CSV value')
    with path.open('w', encoding='utf-8', newline='') as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def data(pdf=None):
    if pdf:
        return [dict(quantity=k, index=i, x=float(x), paper=float(y))
                for k, points in zip(LIMITS, curves(pdf, 2))
                for i, (x, y) in enumerate(points)]
    with REFERENCE.open(encoding='utf-8') as fp:
        rows = [dict(quantity=r['quantity'], index=int(r['index']),
                     x=float(r['x']), paper=float(r['paper'])) for r in csv.DictReader(fp)]
    if any(r['quantity'] not in LIMITS for r in rows):
        raise ValueError('Unknown reference quantity')
    for k in LIMITS:
        if [r['index'] for r in rows if r['quantity'] == k] != list(range(sum(r['quantity'] == k for r in rows))):
            raise ValueError('Reference indices must retain vertex order')
    validate_groups([[(r['x'], r['paper']) for r in rows if r['quantity'] == k] for k in LIMITS])
    return rows


def solve(x):
    result = {'x': x}
    for n in (3, 4):
        row = stationary(models(n), x, *PARAMETERS)
        result.update({f'n{n}_{k}': v for k, v in row.items()})
    return result


def check(row):
    from birnbaum_ideal import check as implementation
    return implementation(row)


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
                corrections.append(dict(cutoff=n, x=raw['x'], old_hermiticity=values['hermiticity'],
                                        g2_relative_change=clean['g2']/values['g2']-1, **clean))
                row.update({prefix+k: v for k, v in clean.items()})
        check(row)
        checked.append(row)
    return checked, corrections


def compare(points, states):
    from birnbaum_ideal import compare as implementation
    metrics, rows = implementation(points, states)
    metrics.update(figure='Nature 436 (2005) Supplement Fig. 1, black dashed zz',
                   drive_mode='z', paper_reproduced=False)
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path, help='extract original vertices instead of using reference.csv')
    parser.add_argument('--output', type=Path, required=True, help='metrics.json')
    parser.add_argument('--workers', type=int, default=1)
    parser.add_argument('--states', type=Path, help='recompute comparison only from archived states.csv')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    dest = args.output.parent
    dest.mkdir(exist_ok=True, parents=True)
    points = data(args.pdf)
    write_csv(dest/'reference.csv', points)
    if args.states:
        with args.states.open(encoding='utf-8', newline='') as fp:
            states = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fp)]
    else:
        states = []
        with ProcessPoolExecutor(args.workers) as pool, (dest/'states.csv').open('w', encoding='utf-8', newline='') as fp:
            for row in pool.map(solve, sorted({p['x'] for p in points})):
                if any(not math.isfinite(v) for v in row.values()):
                    raise ValueError('Nonfinite stationary state')
                if not states:
                    writer = csv.DictWriter(fp, fieldnames=list(row), lineterminator='\n')
                    writer.writeheader()
                writer.writerow(row)
                fp.flush()
                states.append(row)
    if any(not math.isfinite(v) for r in states for v in r.values()):
        raise ValueError('Nonfinite archived state')
    if args.states:
        write_csv(dest/'states.csv', states)
    checked, corrections = refine_invalid(states)
    metrics, rows = compare(points, checked)
    metrics['refinements'] = corrections
    metrics['max_hermiticity'] = max(r[f'n{n}_hermiticity'] for r in checked for n in (3, 4))
    metrics['reference_sha256'] = hashlib.sha256((dest/'reference.csv').read_bytes()).hexdigest()
    write_csv(dest/'comparison.csv', rows)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
