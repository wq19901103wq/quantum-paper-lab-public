"""Frozen field contrasts, conditional binomial delta method; Python 3.11 stdlib."""
import argparse
import csv
import json
import math
from pathlib import Path

from sivak_allocation import ROOT, RUNS, CENTRES, TIMES, load, fit, ler, log_ler_derivative, evaluate

METHODS = ('eq8', 'fig5c')
LABELS = tuple(m+'_'+f for m in METHODS for f in 'AB')


def field(prob, method, runs):
    """Merge shared-count derivatives before forming any variance."""
    means, gradients, speeds = [], [], {}
    for d in (13, 15):
        ideal = (d, 'ideal', -1)
        a = 2/(d+1)
        mean, grad = 0.0, dict.fromkeys(prob, 0.0)
        for run in runs:
            keys = [(d, run, t) for t in TIMES]
            q = [(ler(prob[ideal])/ler(prob[k]))**a for k in keys]
            beta, dq = fit(q, method)
            speeds[f'{d}_{run}'] = beta
            mean += beta/len(runs)
            for i, k in enumerate(keys):
                grad[k] += -dq[i]*a*q[i]*log_ler_derivative(prob[k])/len(runs)
                grad[ideal] += dq[i]*a*q[i]*log_ler_derivative(prob[ideal])/len(runs)
        means.append(mean)
        gradients.append(grad)
    if min(means) <= 0:
        raise ValueError('Nonpositive mean speed')
    g = {k: 100*(gradients[1][k]/means[0] -
                 means[1]*gradients[0][k]/means[0]**2) for k in prob}
    return 100*(means[1]/means[0]-1), means, g, speeds


def covariance(grads, variance, keys):
    return [[sum(a[k]*b[k]*variance[k] for k in keys) for b in grads] for a in grads]


def contrast(cov, i, j):
    """Quantity j minus quantity i, in percentage points."""
    return math.sqrt(max(0.0, cov[i][i]+cov[j][j]-2*cov[i][j]))


def analyze(root=ROOT):
    counts, archive, curves, scatter, hashes = load(root)
    keys = sorted(counts)
    p = {k: counts[k][0]/counts[k][1] for k in keys}
    var = {k: p[k]*(1-p[k])/counts[k][1] for k in keys}
    rows, grads, values = [], [], []
    numeric_abs = numeric_rel = archive_error = 0.0
    archived = {(int(r['d']), r['run'], int(r['epoch'])): r for r in archive}
    curve = {(int(r['d']), int(r['epoch'])): r for r in curves}
    dots = {(int(r['d']), int(r['epoch'])): r for r in scatter}
    from sivak_allocation import coordinates
    for method in METHODS:
        overall, means, _, coords, _ = evaluate(p, method)
        fields = ('x', 'y') if method == 'eq8' else ('rx', 'ry')
        for (d, run), points in coords.items():
            for t, point in zip(CENTRES, points):
                row = archived[d, run, t]
                if row['included'] != 'True' or row['eligible'] != 'True':
                    raise ValueError('Archived screen mismatch')
                q = (ler(p[d, 'ideal', -1])/ler(p[d, run, t]))**(2/(d+1))
                if not .75 < q < 1:
                    raise ValueError('Fixed screen failed')
                archive_error = max(archive_error, *(abs(v-float(row[f])) for v, f in zip(point, fields)))
        paper = []
        for d in (13, 15):
            q = [(float(curve[d,t]['floor'])/float(curve[d,t]['ler']))**(2/(d+1)) for t in TIMES]
            pts = coordinates(q, method) if method == 'eq8' else [(float(dots[d,t]['x']), float(dots[d,t]['y'])) for t in CENTRES]
            paper.append(sum(x*y for x,y in pts)/sum(x*x for x,y in pts))
        pc = 100*(paper[1]/paper[0]-1)
        rows.append(dict(method=method, field='overall', d13=means[0], d15=means[1],
                         change_pct=overall, paper_d13=paper[0], paper_d15=paper[1],
                         delta_d13=means[0]-paper[0], delta_d15=means[1]-paper[1],
                         paper_change_pct=pc, delta_change_pp=overall-pc))
        for name in 'AB':
            runs = tuple(r for r in RUNS if r.startswith(name))
            value, ms, grad, speeds = field(p, method, runs)
            values.append(value)
            grads.append(grad)
            rows.append(dict(method=method, field=name, d13=ms[0], d15=ms[1],
                             change_pct=value, paper_d13=None, paper_d15=None,
                             delta_d13=None, delta_d15=None, paper_change_pct=None,
                             delta_change_pp=None))
            for k in keys:
                for scale in (1e-4, 5e-5):
                    h = p[k]*scale
                    plus, minus = dict(p), dict(p)
                    plus[k] += h
                    minus[k] -= h
                    numeric = (field(plus, method, runs)[0]-field(minus, method, runs)[0])/(2*h)
                    numeric_abs = max(numeric_abs, abs(numeric-grad[k]))
                    numeric_rel = max(numeric_rel, abs(numeric-grad[k])/max(1, abs(grad[k])))
    if numeric_rel > 1e-4 or archive_error > 1e-8:
        raise ValueError('Reconstruction or numerical derivative mismatch')
    cov = covariance(grads, var, keys)
    ideal = covariance(grads, var, [k for k in keys if k[1] == 'ideal'])
    policy = covariance(grads, var, [k for k in keys if k[1] != 'ideal'])
    contrasts = []
    for i,j in ((0,1),(2,3),(0,2),(1,3)):
        contrasts.append(dict(quantity=LABELS[j]+' minus '+LABELS[i],
                              difference_pp=values[j]-values[i], se_pp=contrast(cov,i,j),
                              se_ignoring_covariance_pp=math.sqrt(cov[i][i]+cov[j][j]),
                              shared_reference_variance_pp2=ideal[i][i]+ideal[j][j]-2*ideal[i][j],
                              policy_variance_pp2=policy[i][i]+policy[j][j]-2*policy[i][j],
                              se_without_reference_pp=contrast(policy,i,j)))
    return dict(paper_reproduced=False, new_training_shots=0, new_decoding_shots=0,
                independent_counts=len(keys), existing_shots=sum(n for k,n in counts.values()),
                centres=list(CENTRES), input_sha256=hashes, comparisons=rows,
                labels=LABELS, values_pct=values, se_pp=[math.sqrt(cov[i][i]) for i in range(4)],
                covariance_pp2=cov, shared_reference_covariance_pp2=ideal,
                policy_covariance_pp2=policy, contrasts=contrasts,
                checks=dict(archive_max_abs_error=archive_error,
                            numeric_max_abs_error=numeric_abs, numeric_max_scaled_error=numeric_rel),
                assumptions=['Independent binomial count batches; shared references and endpoints merged.',
                             'Fixed training and centres; plug-in first order only, no resampling.',
                             'Training seed, field population, digitization and screen uncertainty excluded.',
                             'Stratified paper values unavailable; null is not zero.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    with (args.output.parent/'comparison.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['comparisons'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])


if __name__ == '__main__':
    main()
