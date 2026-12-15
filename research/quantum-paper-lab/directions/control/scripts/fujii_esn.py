"""Compare all Fig. 14 points, in PDF drawing order, against paired ESNs."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]/'results/fujii-esn-20261215'
SIZES = (10, 20, 30, 50, 100, 200, 300, 500)
CASES = ('I', 'II')
FIELDS = ('stm', 'pc', 'pc_without_zero', 'zero', 'stm_background', 'pc_background', 'rank')
AXES = ('stm', 'pc', 'pc_without_zero', 'stm_short', 'pc_short')


def load_trials(path):
    with np.load(path, allow_pickle=False) as z:
        x = z['capacities']
        if (tuple(z['sizes']) != SIZES or tuple(z['fields']) != FIELDS
                or not np.array_equal(z['radii'], np.arange(1, 41)/20)
                or x.shape != (8, 100, 2, 40, 7) or not np.isfinite(x).all()):
            raise ValueError('unexpected trials')
    rank = x[..., -1]
    if (np.any(rank != np.floor(rank)) or np.any(rank < 1)
            or np.any(rank > np.array(SIZES)[:, None, None, None]+1)
            or np.any((x[..., 4:6] < 0) | (x[..., 4:6] > 1))
            or np.max(abs(x[..., 1]-x[..., 2]-x[..., 3])) > 1e-12
            or np.max(abs(x[..., 3]+x[..., 5])) > 1+1e-12):
        raise ValueError('invalid capacity decomposition or rank')
    return x


def references(path):
    result = {}
    with path.open(newline='') as stream:
        for item in csv.DictReader(stream):
            key = item['case'], int(item['size']), int(item['point'])
            values = {name: float(item[name]) for name in ('stm', 'pc', 'stm_sd', 'pc_sd')}
            if (key in result or not all(math.isfinite(v) for v in values.values())
                    or min(values['stm_sd'], values['pc_sd']) < 0):
                raise ValueError(key)
            result[key] = values
    if result.keys() != {(c, n, k) for c in CASES for n in SIZES for k in range(1, 41)}:
        raise ValueError('incomplete figure')
    return result


def with_window(x, path):
    with np.load(path, allow_pickle=False) as z:
        w = z['window']
        if (tuple(z['sizes']) != SIZES or not np.array_equal(z['radii'], np.arange(1,41)/20)
                or w.shape != (*x.shape[:-1],4) or not np.isfinite(w).all()):
            raise ValueError('unexpected window archive')
    error = float(np.max(abs(x[...,4:6]-w[...,2:])))
    if error > 1e-6:
        raise ValueError(f'background mismatch {error}')
    return np.concatenate((x[...,:3], w[...,:2]), axis=-1), error


def compare(x, paper):
    means, sd = x.mean(axis=1), x.std(axis=1, ddof=1)
    for c, case in enumerate(CASES):
        for i, n in enumerate(SIZES):
            for k in range(40):
                ref = paper[case, n, k+1]
                row = dict(case=case, size=n, point=k+1, assumed_radius=(k+1)/20,
                           **{'paper_'+key: v for key, v in ref.items()})
                for axis, name in enumerate(AXES):
                    obs = name.split('_')[0]
                    mu, sigma = float(means[i,c,k,axis]), float(sd[i,c,k,axis])
                    delta = mu-ref[obs]
                    tol = .3*math.hypot(sigma, ref[obs+'_sd']) + (.005 if obs == 'pc' else .02)
                    row.update({name: mu, name+'_sd': sigma, name+'_delta': delta,
                                name+'_tol': tol, name+'_pass': abs(delta) <= tol})
                row['both'] = row['stm_pass'] and row['pc_pass']
                row['both_without_zero'] = row['stm_pass'] and row['pc_without_zero_pass']
                row['both_short'] = row['stm_short_pass'] and row['pc_short_pass']
                yield row


def summary(rows):
    result = dict(points=len(rows), both=sum(r['both'] for r in rows),
                  both_short=sum(r['both_short'] for r in rows),
                  both_without_zero=sum(r['both_without_zero'] for r in rows))
    for name in AXES:
        key = name+'_delta'
        worst = max(rows, key=lambda x: abs(x[key]))
        obs = 'paper_'+name.split('_')[0]+'_sd'
        err = [abs(r[name+'_sd']-r[obs]) for r in rows]
        result[name] = dict(sd_rmse=math.sqrt(math.fsum(v*v for v in err)/len(err)),
                            sd_median_absolute_error=float(np.median(err)),
                            passed=sum(r[name+'_pass'] for r in rows),
                            rmse=math.sqrt(math.fsum(r[key]**2 for r in rows)/len(rows)),
                            mean_delta=math.fsum(r[key] for r in rows)/len(rows),
                            largest_signed_delta=worst[key],
                            location=[worst[k] for k in ('case', 'size', 'point')])
    return result


def run(reference, trials, window, output):
    values, error = with_window(load_trials(trials), window)
    rows = list(compare(values, references(reference)))
    result = dict(figure=14, cases=list(CASES), networks=800, settings=64000,
                  paper_reproduced=False, figure_passed=all(r['both'] for r in rows),
                  order='Assumed radii 0.05, 0.10, ..., 2.00 in PDF path order within size and case',
                  main='STM and PC from delay 0, subtract each delay-500 score before summing',
                  diagnostic='Remove the background-adjusted delay-zero term only from PC',
                  short_diagnostic='STM 0..50 and PC 1..10 with the same delay-500 correction',
                  max_background_mismatch=error,
                  sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (reference, trials, window)},
                  total=summary(rows), by_case={}, by_series={})
    for case in CASES:
        group = [r for r in rows if r['case'] == case]
        result['by_case'][case] = summary(group)
        result['by_series'][case] = {str(n): summary([r for r in group if r['size'] == n])
                                     for n in SIZES}
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name('comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--reference', type=Path, default=ROOT/'reference.csv')
    ap.add_argument('--trials', type=Path, default=ROOT/'trials.npz')
    ap.add_argument('--window', type=Path, default=ROOT/'window.npz')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    print(run(args.reference, args.trials, args.window, args.output)['total'])
