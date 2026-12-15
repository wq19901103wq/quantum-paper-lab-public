"""Joint fixed-centre conditional binomial resampling; Python 3.11 stdlib."""
import argparse
from bisect import bisect_left
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import statistics

from sivak_allocation import ROOT, RUNS, TIMES, CENTRES, load, ler, evaluate
from sivak_fields import METHODS, LABELS, field, covariance

SEED = 251108493
DRAWS = 10000
PAIRS = ((0, 1), (2, 3), (0, 2), (1, 3), (4, 5))
NAMES = list(LABELS) + ['eq8_overall', 'fig5c_overall']
NAMES += ['eq8_B-A', 'fig5c_B-A', 'A_fig5c-eq8',
          'B_fig5c-eq8', 'overall_fig5c-eq8']


def binomial_cdf(n, p, tol=1e-15):
    """Mode-relative recurrence; geometric bound on omitted exact-arithmetic mass."""
    if n < 0 or not 0 <= p <= 1:
        raise ValueError('Invalid binomial')
    if p == 0 or p == 1:
        return (0 if p == 0 else n), [1.0], 0.0
    mode = min(n, math.floor((n+1)*p))
    weights = {mode: 1.0}
    omitted = 0.0
    for direction in (-1, 1):
        k, w = mode, 1.0
        while 0 <= k+direction <= n:
            ratio = (k/(n-k+1)*(1-p)/p if direction < 0
                     else (n-k)/(k+1)*p/(1-p))
            bound = w*ratio/(1-ratio) if ratio < 1 else math.inf
            if bound <= tol:
                omitted += bound
                break
            w *= ratio
            k += direction
            weights[k] = w
    lo, hi = min(weights), max(weights)
    total = math.fsum(weights.values())
    cumulative, cdf = 0.0, []
    for k in range(lo, hi+1):
        cumulative += weights[k]/total
        cdf.append(cumulative)
    cdf[-1] = 1.0
    return lo, cdf, omitted/total


def refit(prob):
    """All 32 fits share exactly the same probability dictionary."""
    values, means, bad_screen, negative = [], {}, False, False
    for method in METHODS:
        for d in (13, 15):
            for run in RUNS:
                q = [(ler(prob[d, 'ideal', -1])/ler(prob[d, run, t]))**(2/(d+1))
                     for t in TIMES]
                bad_screen |= any(not .75 < v < 1 for v in q[1:-1])
                gap = [1-v if method == 'eq8' else 1/v-1 for v in q]
                den = sum(v*v for v in gap[1:-1])
                if den <= 0:
                    raise ValueError('Degenerate fit')
                slope = sum(gap[i]*5*(gap[i-1]-gap[i+1])
                            for i in range(1, 13))/den
                negative |= slope <= 0
                means[method, d, run] = slope
        for group in ('A', 'B'):
            ms = [statistics.fmean(means[method, d, r] for r in RUNS
                                   if r.startswith(group)) for d in (13, 15)]
            if min(ms) <= 0:
                raise ValueError('Nonpositive aggregate speed')
            values.append(100*(ms[1]/ms[0]-1))
    for method in METHODS:
        ms = [statistics.fmean(means[method, d, r] for r in RUNS) for d in (13, 15)]
        if min(ms) <= 0:
            raise ValueError('Nonpositive aggregate speed')
        values.append(100*(ms[1]/ms[0]-1))
    values.extend(values[j]-values[i] for i, j in PAIRS)
    if not all(math.isfinite(v) for v in values):
        raise ValueError('Nonfinite fit')
    return values, bad_screen, negative


def quantile(sorted_values, p):
    index = (len(sorted_values)-1)*p
    lo = math.floor(index)
    hi = math.ceil(index)
    return sorted_values[lo]+(sorted_values[hi]-sorted_values[lo])*(index-lo)


def summary(values):
    ordered = sorted(values)
    return dict(mean=statistics.fmean(values), sd=statistics.stdev(values),
                low95=quantile(ordered, .025), high95=quantile(ordered, .975))


def analyze(root=ROOT, draws=DRAWS, seed=SEED):
    if draws < 2:
        raise ValueError('At least two draws required')
    counts, _, _, _, hashes = load(root)
    for relative in ('scripts/sivak_allocation.py', 'scripts/sivak_fields.py',
                     'results/sivak-fields-20261216/metrics.json'):
        hashes[relative] = hashlib.sha256((root/relative).read_bytes()).hexdigest()
    keys = sorted(counts)
    p = {k: counts[k][0]/counts[k][1] for k in keys}
    variance = {k: p[k]*(1-p[k])/counts[k][1] for k in keys}
    point, _, _ = refit(p)
    grads, original = [], []
    for method in METHODS:
        for group in 'AB':
            value, _, gradient, _ = field(p, method, tuple(r for r in RUNS if r.startswith(group)))
            original.append(value)
            grads.append(gradient)
    for method in METHODS:
        value, _, gradient, _, _ = evaluate(p, method)
        original.append(value)
        grads.append(gradient)
    cov = covariance(grads, variance, keys)
    ses = [math.sqrt(cov[i][i]) for i in range(6)]
    for i, j in PAIRS:
        original.append(original[j]-original[i])
        ses.append(math.sqrt(max(0, cov[i][i]+cov[j][j]-2*cov[i][j])))
    archived = json.loads((root/'results/sivak-fields-20261216/metrics.json').read_text())
    errors = [abs(point[i]-original[i]) for i in range(11)]
    errors += [abs(point[i]-archived['values_pct'][i]) for i in range(4)]
    errors += [abs(cov[i][j]-archived['covariance_pp2'][i][j])
               for i in range(4) for j in range(4)]
    for index, row in enumerate(archived['contrasts']):
        errors += [abs(point[6+index]-row['difference_pp']),
                   abs(ses[6+index]-row['se_pp'])]
    error = max(errors)
    if error > 1e-8:
        raise ValueError('First order regression mismatch')
    tables, tails = [], []
    for key in keys:
        k, n = counts[key]
        lo, cdf, tail = binomial_cdf(n, k/n)
        tables.append((lo, cdf, n))
        tails.append(dict(d=key[0], run=key[1], epoch=key[2],
                          support_low=lo, support_high=lo+len(cdf)-1,
                          omitted_mass_upper=tail))
    rng = random.Random(seed)
    samples = [[] for _ in NAMES]
    anomaly = dict(invalid=0, count_below25=0, screen_outside=0, nonpositive_trajectory=0)
    opposite = [0, 0, 0]
    for _ in range(draws):
        sampled = [lo+bisect_left(cdf, rng.random()) for lo, cdf, n in tables]
        anomaly['count_below25'] += any(k < 25 for k in sampled)
        prob = {key: k/tables[i][2] for i, (key, k) in enumerate(zip(keys, sampled))}
        try:
            vals, screen, negative = refit(prob)
        except (ValueError, ZeroDivisionError, OverflowError):
            anomaly['invalid'] += 1
            continue
        anomaly['screen_outside'] += screen
        anomaly['nonpositive_trajectory'] += negative
        for column, value in zip(samples, vals):
            column.append(value)
        flags = [vals[0]*vals[1] < 0, vals[2]*vals[3] < 0]
        for i, flag in enumerate(flags+[all(flags)]):
            opposite[i] += flag
    valid = len(samples[0])
    if valid < 2:
        raise ValueError('Insufficient valid joint draws')
    paper = {row['method']: row for row in archived['comparisons'] if row['field'] == 'overall'}
    rows = []
    for i, name in enumerate(NAMES):
        row = dict(quantity=name, point=point[i], first_order_se=ses[i], **summary(samples[i]))
        row.update(mean_minus_point=row['mean']-point[i], sd_minus_first_order=row['sd']-ses[i])
        paper_value = paper[METHODS[i-4]]['paper_change_pct'] if i in (4, 5) else None
        row.update(paper_change_pct=paper_value,
                   point_minus_paper_pp=point[i]-paper_value if paper_value is not None else None)
        rows.append(row)
    return dict(paper_reproduced=False, draws=draws, seed=seed, valid_draws=valid,
                independent_counts=len(keys), existing_shots=sum(n for k, n in counts.values()),
                new_training_shots=0, new_decoding_shots=0, centres=list(CENTRES),
                input_sha256=hashes, comparisons=rows,
                first_order_max_abs_error=error,
                anomaly_counts=anomaly,
                anomaly_fractions={k: v/draws for k, v in anomaly.items()},
                opposite_direction=dict(zip(('eq8', 'fig5c', 'both_methods'),
                                            (v/valid for v in opposite))),
                opposite_direction_denominator=valid,
                truncation=dict(per_count=tails,
                                joint_union_upper=sum(t['omitted_mass_upper'] for t in tails),
                                floating_point_roundoff_included=False),
                limitations=['Conditional plug-in frequencies, not real-world probabilities.',
                             'Fixed centres, no rescreening; intervals condition on all fits valid.',
                             'Unknown count correlations, training and field variation, model and digitization errors excluded.',
                             'Tail bounds assume exact arithmetic; binary64 recurrence and CDF rounding additional.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n',
                           encoding='utf-8')
    with (args.output.parent/'comparison.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['comparisons'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])


if __name__ == '__main__':
    main()
