"""Can a single nonnegative variance multiplier meet every original stroke?"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]/'results'


def intersect(values):
    bounds = []
    for ms, raw, paper, radius in values:
        if not (raw > 0 and paper > 0 and radius > 0):
            raise ValueError("expected positive variance and tolerance")
        bounds.append((max(0., (paper-radius)/raw), (paper+radius)/raw, ms))
    lo, _, lower_ms = max(bounds, key=lambda b: b[0])
    _, hi, upper_ms = min(bounds, key=lambda b: b[1])
    return dict(lower=lo, upper=hi, lower_ms=lower_ms, upper_ms=upper_ms,
                feasible=lo <= hi)


def compare(reference):
    with reference.open(newline='') as f:
        ref = {(r['method'], r['kind'], int(r['exposure_ms'])):
               (float(r['paper']), float(r['tolerance'])) for r in csv.DictReader(f)}
    curves = defaultdict(list)
    for name in ('author-detection', 'author-phase-detection'):
        data = json.loads((ROOT/f'{name}-full-20261102/metrics.json').read_text())
        for r in data['records']:
            algorithm, ms = r['algorithm'], r['exposure_ms']
            if name == 'author-phase-detection' and algorithm == 'sr_npr':
                continue
            method = 'gn' if algorithm.startswith('gn_') else algorithm
            for kind in ('empty', 'occupied'):
                curves[algorithm, kind].append((ms, r[kind+'_var'], *ref[method, kind, ms]))
    if len(curves) != 18 or any(len({row[0] for row in rows}) != 12 or len(rows) != 12
                                for rows in curves.values()):
        raise ValueError("incomplete exposure grid")
    return [dict(algorithm=alg, kind=kind, **intersect(values))
            for (alg, kind), values in sorted(curves.items())]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('reference', type=Path)
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    rows = compare(args.reference)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
