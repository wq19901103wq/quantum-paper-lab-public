"""Frozen embedded Fig.5c binomial allocation diagnostic; standard library only.

Run: python3 -B scripts/sivak_allocation.py --output /tmp/allocation/metrics.json
All allocations are conditional plug-in shot budgets, not new decoding.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = tuple(g+str(i) for g in 'AB' for i in range(1, 5))
TIMES = tuple(range(210, 341, 10))
CENTRES = TIMES[1:-1]


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def ler(p):
    if not 0 < p < .5:
        raise ValueError('Failure probability must be strictly between 0 and 0.5')
    return -math.expm1(math.log1p(-2*p)/10)/2


def log_ler_derivative(p):
    return .1*math.exp(-.9*math.log1p(-2*p))/ler(p)


def load(root=ROOT):
    embedded = root/'results/rl-qec-embedded-20261214'
    paths = sorted((embedded/'blocks').glob('*.csv'))
    if len(paths) != 112:
        raise ValueError('Expected 112 embedded blocks')
    cells, hashes = {}, {}
    def record(path):
        hashes[str(path.relative_to(root))] = hashlib.sha256(path.read_bytes()).hexdigest()
        return read(path)
    def add(key, row):
        k, n = int(row['failures']), int(row['shots'])
        if key in cells or not 25 <= k < n/2:
            raise ValueError('Duplicate, sparse or invalid count')
        cells[key] = (k, n)
    for path in paths:
        rows = record(path)
        if len(rows) != 1:
            raise ValueError('Expected single block')
        r = rows[0]
        idx, epoch = divmod(int(r['seed'])-920000000, 1000)
        if not 0 <= idx < 8 or epoch not in TIMES or int(r['d']) != 13 or int(r['epoch']) != epoch:
            raise ValueError('Invalid embedded seed/grid')
        add((13, RUNS[idx], epoch), r)
    for r in record(root/'results/rl-qec-endpoints-20261214/counts.csv'):
        d, run, t = int(r['d']), r['run'], int(r['epoch'])
        if d in (13, 15) and (run == 'ideal' or d == 15 and run in RUNS and t in TIMES):
            add((d, run, t), r)
    expected = {(d, r, t) for d in (13, 15) for r in RUNS for t in TIMES}
    expected |= {(d, 'ideal', -1) for d in (13, 15)}
    if set(cells) != expected:
        raise ValueError('Incomplete independent count grid')
    archive = record(embedded/'centres.csv')
    curves = record(root/'results/rl-qec-scaling-20261213/fig5b.csv')
    scatter = record(root/'results/rl-qec-scaling-20261213/paired.csv')
    return cells, archive, curves, scatter, hashes


def coordinates(q, method):
    gap = [1-v if method == 'eq8' else 1/v-1 for v in q]
    return [(gap[i], 5*(gap[i-1]-gap[i+1])) for i in range(1, 13)]


def fit(q, method):
    points = coordinates(q, method)
    den = sum(x*x for x, y in points)
    if den <= 0:
        raise ValueError('Degenerate fit')
    beta = sum(x*y for x, y in points)/den
    dg = [0.0]*14
    for i, (x, y) in enumerate(points, 1):
        dg[i] += (y-2*beta*x)/den
        dg[i-1] += 5*x/den
        dg[i+1] -= 5*x/den
    dq = [v*(-1 if method == 'eq8' else -1/q[i]**2) for i, v in enumerate(dg)]
    return beta, dq


def evaluate(prob, method):
    slopes, derivatives, coords = {}, {}, {}
    for d in (13, 15):
        ideal = (d, 'ideal', -1)
        a = 2/(d+1)
        for run in RUNS:
            keys = [(d, run, t) for t in TIMES]
            q = [(ler(prob[ideal])/ler(prob[k]))**a for k in keys]
            beta, dq = fit(q, method)
            slopes[d, run] = beta
            coords[d, run] = coordinates(q, method)
            deriv = {k: dq[i]*(-a*q[i]*log_ler_derivative(prob[k])) for i, k in enumerate(keys)}
            deriv[ideal] = sum(dq[i]*a*q[i]*log_ler_derivative(prob[ideal]) for i in range(14))
            derivatives[d, run] = deriv
    means = [sum(slopes[d, r] for r in RUNS)/8 for d in (13, 15)]
    if min(means) <= 0:
        raise ValueError('Nonpositive mean speed')
    gradient = dict.fromkeys(prob, 0.0)
    for (d, run), deriv in derivatives.items():
        factor = (-100*means[1]/means[0]**2 if d == 13 else 100/means[0])/8
        for k, v in deriv.items():
            gradient[k] += factor*v
    return 100*(means[1]/means[0]-1), means, gradient, coords, slopes


def allocate(weights, budget, lower):
    """Continuous KKT water filling, then exact-budget integer rounding.

    Rounding uses largest remainders; continuous optimum and integer variance
    are reported separately (integer global optimality is not asserted).
    """
    if budget < sum(lower) or any(v < 0 or not math.isfinite(v) for v in weights):
        raise ValueError('Infeasible budget or weights')
    free = set(range(len(weights)))
    out = list(map(float, lower))
    while free:
        remaining = budget-sum(out[i] for i in range(len(out)) if i not in free)
        total = sum(weights[i] for i in free)
        proposal = {i: remaining*weights[i]/total if total else remaining/len(free) for i in free}
        bound = {i for i in free if proposal[i] < lower[i]}
        if not bound:
            for i in free:
                out[i] = proposal[i]
            break
        free -= bound
    integer = [max(lower[i], math.floor(v)) for i, v in enumerate(out)]
    extra = budget-sum(integer)
    for i in sorted(range(len(out)), key=lambda i: out[i]-integer[i], reverse=True)[:extra]:
        integer[i] += 1
    if sum(integer) != budget or any(n < lo for n, lo in zip(integer, lower)):
        raise ValueError('Allocation budget mismatch')
    return out, integer


def analyze(root=ROOT):
    counts, archive, curves, scatter, hashes = load(root)
    keys = sorted(counts)
    prob = {k: counts[k][0]/counts[k][1] for k in keys}
    current = [counts[k][1] for k in keys]
    budget = sum(current)
    archived = {(int(r['d']), r['run'], int(r['epoch'])): r for r in archive}
    curve = {(int(r['d']), int(r['epoch'])): r for r in curves}
    dots = {(int(r['d']), int(r['epoch'])): r for r in scatter}
    comparisons, diagnostics = [], {}
    for method, fields in [('eq8', ('x', 'y')), ('fig5c', ('rx', 'ry'))]:
        change, means, grad, coords, slopes = evaluate(prob, method)
        error = 0.0
        for (d, run), points in coords.items():
            for t, point in zip(CENTRES, points):
                r = archived[d, run, t]
                if r['included'] != 'True' or r['eligible'] != 'True':
                    raise ValueError('Archived centre not eligible')
                error = max(error, *(abs(v-float(r[f])) for v, f in zip(point, fields)))
                q = (ler(prob[d, 'ideal', -1])/ler(prob[d, run, t]))**(2/(d+1))
                if not .75 < q < 1:
                    raise ValueError('Fixed centre fails original screen')
        paper = []
        for d in (13, 15):
            q = [(float(curve[d, t]['floor'])/float(curve[d, t]['ler']))**(2/(d+1)) for t in TIMES]
            points = coordinates(q, method) if method == 'eq8' else [(float(dots[d,t]['x']), float(dots[d,t]['y'])) for t in CENTRES]
            for t, point in zip(CENTRES, points):
                error = max(error, *(abs(v-float(archived[d,'paper',t][f])) for v,f in zip(point,fields)))
            paper.append(sum(x*y for x,y in points)/sum(x*x for x,y in points))
        if error > 1e-8:
            raise ValueError('Rebuilt centres differ from archive')
        paper_change = 100*(paper[1]/paper[0]-1)
        comparisons.append(dict(method=method, paper_d13=paper[0], paper_d15=paper[1],
                                 local_d13=means[0], local_d15=means[1],
                                 delta_d13=means[0]-paper[0], delta_d15=means[1]-paper[1],
                                 paper_change_pct=paper_change, local_change_pct=change,
                                 delta_change_pp=change-paper_change))
        # Central differences in independent failure probabilities at two step sizes.
        max_relative = 0.0
        max_absolute = 0.0
        for k in keys:
            for scale in (1e-4, 5e-5):
                h = prob[k]*scale
                plus, minus = dict(prob), dict(prob)
                plus[k] += h
                minus[k] -= h
                numeric = (evaluate(plus, method)[0]-evaluate(minus, method)[0])/(2*h)
                max_absolute = max(max_absolute, abs(numeric-grad[k]))
                max_relative = max(max_relative, abs(numeric-grad[k])/max(1, abs(grad[k])))
        if max_relative > 1e-4:
            raise ValueError('Derivative cross-check failed')
        c = [grad[k]**2*prob[k]*(1-prob[k]) for k in keys]
        weights = [math.sqrt(v) for v in c]
        minimum = [math.ceil(25/prob[k]) for k in keys]
        plans = {'current': (list(map(float,current)), current)}
        plans['same_budget_optimal'] = allocate(weights, budget, [1]*len(keys))
        plans['same_budget_min25'] = allocate(weights, budget, minimum)
        extra = round(.1*budget)
        plans['retain_plus10pct'] = allocate(weights, budget+extra, current)
        allocations = {}
        for name, (continuous, integer) in plans.items():
            rows = [dict(d=k[0], run=k[1], epoch=k[2], failures=counts[k][0],
                         p=prob[k], gradient_pp_per_probability=grad[k],
                         current_shots=current[i], continuous_shots=continuous[i],
                         shots=integer[i], added_shots=integer[i]-current[i],
                         expected_failures=integer[i]*prob[k],
                         variance_pp2=c[i]/integer[i]) for i,k in enumerate(keys)]
            grouped = {}
            for r in rows:
                group = str(r['d'])+('_ideal' if r['run']=='ideal' else '_policy')
                grouped[group] = grouped.get(group,0)+r['variance_pp2']
            allocations[name] = dict(budget=sum(integer), se_pp=math.sqrt(sum(c[i]/integer[i] for i in range(len(keys)))),
                                     continuous_se_pp=math.sqrt(sum(c[i]/n for i,n in enumerate(continuous))),
                                     variance_by_source_pp2=grouped, counts=rows,
                                     top_variance=sorted(rows,key=lambda r:r['variance_pp2'],reverse=True)[:8],
                                     top_added=sorted(rows,key=lambda r:r['added_shots'],reverse=True)[:8])
        diagnostics[method] = dict(archive_max_abs_error=error,
                                  derivative_max_relative_error=max_relative,
                                  derivative_max_absolute_error=max_absolute,
                                  per_trajectory=[dict(d=d,run=r,speed=v) for (d,r),v in slopes.items()],
                                  allocations=allocations)
    return dict(paper_reproduced=False, new_training_shots=0, new_decoding_shots=0,
                centres=list(CENTRES), independent_counts=len(keys), current_budget=budget,
                input_sha256=hashes, comparisons=comparisons, diagnostics=diagnostics,
                assumptions=[
                    'Fixed trajectories and 12 centres; no window search or resampling.',
                    'Variance=sum_i gradient_i^2 p_i(1-p_i)/n_i in percentage-point squared units.',
                    'Each ideal reference shared across eight trajectories; overlapping endpoints merged before squaring.',
                    'Independent binomial counts assumed; unknown cross-count covariance is excluded.',
                    'Conditional on observed screening (>=25 failures, .75<q<1); screening changes and nonlinear bias excluded.',
                    'Plug-in probabilities and equal per-shot cost; decode time differs by distance and is not measured.',
                    'Training randomness (four paired keys, two fixed sensitivity fields), paper digitization and model uncertainty excluded.',
                    'Existing training, calibration and decoding are sunk costs; extra budget is hypothetical; direction not established.',
                    'Continuous KKT optimum; integer largest-remainder rounding, no claim of integer global optimum.',
                    'Paper: archived Fig5b curves for eq8; direct Fig5c scatter for reciprocal; supplementary VI B/VIII eq8.',
                ])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    result = analyze()
    output = args.output if args.output.suffix == '.json' else args.output/'metrics.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    with (output.parent/'comparison.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(result['comparisons'][0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(result['comparisons'])


if __name__ == '__main__':
    main()
