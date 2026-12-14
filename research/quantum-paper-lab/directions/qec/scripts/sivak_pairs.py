"""Offline paired Fig.5c fits, Python 3.9 standard library."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = Path('results/rl-qec-embedded-20261214/centres.csv')
RUNS = ('paper',) + tuple(g+str(i) for g in 'AB' for i in range(1, 5))


def slope(points):
    xx = sum(x*x for x, y in points)
    if not xx or not all(math.isfinite(v) for p in points for v in p):
        raise ValueError('Invalid fit')
    return sum(x*y for x, y in points)/xx


def ratio(pairs):
    a, b = (sum(p[j] for p in pairs) for j in (0, 1))
    if min(a, b) <= 0:
        raise ValueError('Nonpositive speed')
    return 100*(b/a-1)


def quantile(values, p):
    a = sorted(values)
    z = (len(a)-1)*p
    k = int(z)
    return a[k]+(z-k)*(a[min(k+1, len(a)-1)]-a[k])


def inference(pairs):
    if len(pairs) != 4:
        raise ValueError('Four paired keys required')
    # Symmetric difference statistic: ratio magnitude is asymmetric under swaps.
    observed = sum(b-a for a, b in pairs)
    flips = [sum(s*(b-a) for s, (a, b) in zip(signs, pairs))
             for signs in itertools.product((-1, 1), repeat=4)]
    boots = [ratio([pairs[i] for i in ids])
             for ids in itertools.product(range(4), repeat=4)]
    return dict(sign_flip_n=16, sign_flip_sum_differences=flips,
                two_sided_p=sum(abs(v) >= abs(observed)-1e-12 for v in flips)/16,
                bootstrap_n=256, bootstrap_changes_pct=boots,
                percentile95_pct=[quantile(boots, .025), quantile(boots, .975)])


def load(path):
    cells = {}
    with path.open(newline='') as f:
        for r in csv.DictReader(f):
            key = (r['run'], int(r['d']), int(r['epoch']))
            if key in cells or r['included'] != 'True' or r['eligible'] != 'True':
                raise ValueError('Duplicate or ineligible centre')
            cells[key] = tuple(float(r[k]) for k in ('x', 'y', 'rx', 'ry'))
    expected = {(r, d, t) for r in RUNS for d in (13, 15) for t in range(220, 331, 10)}
    if set(cells) != expected:
        raise ValueError('Incomplete grid')
    return cells


def calculate(cells):
    rows, details = [], []
    times = list(range(220, 331, 10))
    for size in range(12, 4, -1):
        for first in range(13-size):
            window = times[first:first+size]
            for method, offset in (('eq8', 0), ('fig5c', 2)):
                fits = {r: [slope([cells[r, d, t][offset:offset+2] for t in window])
                            for d in (13, 15)] for r in RUNS}
                pairs = [tuple((fits['A'+str(i)][j]+fits['B'+str(i)][j])/2
                               for j in (0, 1)) for i in range(1, 5)]
                mean = [sum(p[j] for p in pairs)/4 for j in (0, 1)]
                paper = fits['paper']
                row = dict(method=method, start=window[0], end=window[-1], centres=size,
                           role='primary' if size == 12 else 'overlapping_descriptive',
                           paper_d13=paper[0], paper_d15=paper[1],
                           local_d13=mean[0], local_d15=mean[1],
                           delta_d13=mean[0]-paper[0], delta_d15=mean[1]-paper[1],
                           paper_change_pct=ratio([paper]), local_change_pct=ratio(pairs),
                           A_change_pct=ratio([fits['A'+str(i)] for i in range(1, 5)]),
                           B_change_pct=ratio([fits['B'+str(i)] for i in range(1, 5)]))
                row['delta_change_pp'] = row['local_change_pct']-row['paper_change_pct']
                rows.append(row)
                details.append(dict(method=method, start=window[0], end=window[-1],
                                    pairs=pairs, fits=fits, **inference(pairs)))
    return rows, details


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    source = ROOT/INPUT
    rows, details = calculate(load(source))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with (args.output.parent/'comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    result = dict(paper_reproduced=False, input=str(INPUT),
                  input_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  independent_keys=4, new_training_shots=0,
                  comparisons=rows, diagnostics=details)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
