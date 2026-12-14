"""Fig. 3B: temporal trace, survival conditioning and optimal common mode.

Only standard library and the archived neutral_static/neutral_figure solvers.
No fitting, stochastic sampling, or change of the original figure tolerance.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

if __package__:
    from . import neutral_static as fixed, neutral_figure as figure
else:
    import neutral_static as fixed, neutral_figure as figure

ROOT = Path(__file__).resolve().parents[1]
STEPS = (.025, .0125)
TOL = 1e-6


def inner(u, v, h):
    return h * math.fsum((.5 if i in (0, len(u)-1) else 1.) * x*y
                         for i, (x, y) in enumerate(zip(u, v)))


def observables(branches, N):
    """rho_nm=sqrt(w_n w_m)<r_m,r_n>/P, in symmetric sectors.

    The target atomic amplitudes are eta_n sqrt(w_n). Cauchy-Schwarz
    gives max_{||q||=1}|<q,sum w eta r>|²/P = ||sum w eta r||²/P.
    Normalising each r first is an artificial loss-removal diagnostic.
    """
    h = branches[0]['t'][1]
    f = branches[0]['incident']
    r = [b['reflected'] for b in branches[:N+1]]
    p = [inner(x, x, h) for x in r]
    w = [math.comb(N, n)/2**N for n in range(N+1)]
    signs = [-1] + [1]*N
    survival = math.fsum(x*y for x, y in zip(w, p))
    mean = [math.fsum(w[n]*signs[n]*r[n][i] for n in range(N+1))
            for i in range(len(f))]
    normal = [math.fsum(w[n]*signs[n]*r[n][i]/math.sqrt(p[n])
                       for n in range(N+1)) for i in range(len(f))]
    trace = inner(mean, mean, h)/survival
    unit_trace = inner(normal, normal, h)
    # Independent Gram-matrix form also checks multiplicity and trace.
    gram_trace = math.fsum(w[n]*w[m]*signs[n]*signs[m]*inner(r[n], r[m], h)
                          for n in range(N+1) for m in range(N+1))/survival
    loss = math.fsum(w[n]*branches[n]['loss'] for n in range(N+1))
    balance = math.fsum(w[n]*branches[n]['balance'] for n in range(N+1))
    return dict(survival=survival, loss=loss, residual=1-survival-loss-balance,
                baseline=inner(f, normal, h)**2,
                conditional_input=inner(f, mean, h)**2/survival,
                conditional_trace=trace, branch_normalized_trace=unit_trace,
                common_mode_limit=trace, normalized_common_mode_limit=unit_trace,
                gram_error=abs(trace-gram_trace),
                normalization_error=max(abs(inner(f, f, h)-1),
                    abs(inner(mean, mean, h)/(survival*trace)-1),
                    abs(inner(normal, normal, h)/unit_trace-1)),
                balance=max(abs(b['balance']) for b in branches[:N+1]))


def provenance():
    run = json.loads((ROOT/'results/neutral-gates-20261214/run.json').read_text())
    names = ['scripts/neutral_static.py', 'scripts/neutral_figure.py',
             'results/neutral-gates-20261214/reference.csv']
    hashes = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in names}
    for name in names:
        if hashes[name] != run['sha256'][name]:
            raise ValueError('Archived dependency changed: '+name)
    return hashes


def compute():
    hashes = provenance()
    ref = figure.reference()
    with (ROOT/'results/neutral-gates-20261214/curves.csv').open() as stream:
        archived = list(csv.DictReader(stream))
    rows = []
    convergence = baseline_error = balance = normalization = gram_error = 0.
    for model, a in [('printed', 1.), ('half', .5)]:
        for T in (100, 210):
            grids = [[fixed.branch(n, 3., T, a, dt) for n in range(6)] for dt in STEPS]
            for N, paper, tol in figure.calibrate('B', ref['B', str(T)]):
                N = int(N)
                rough, fine = [observables(b, N) for b in grids]
                convergence = max(convergence, *(abs(fine[k]-rough[k]) for k in fine))
                old = next(float(r['value']) for r in archived if r['model'] == model
                           and r['panel'] == 'B' and r['curve'] == str(T) and float(r['x']) == N)
                baseline_error = max(baseline_error, abs(old-fine['baseline']))
                balance = max(balance, fine['balance'])
                normalization = max(normalization, fine['normalization_error'])
                gram_error = max(gram_error, fine['gram_error'])
                row = dict(model=model, a=a, T=T, N=N, paper=paper, tolerance=tol,
                           archived_baseline=old, **fine)
                for k in ('baseline', 'conditional_input', 'conditional_trace', 'branch_normalized_trace'):
                    row[k+'_difference'] = fine[k]-paper
                    row[k+'_passed'] = abs(fine[k]-paper) <= tol
                    row[k+'_gain_over_baseline'] = fine[k]-fine['baseline']
                rows.append(row)
    checks = dict(max_step_change=convergence, max_balance=balance,
                  max_normalization_error=normalization, max_gram_error=gram_error,
                  max_archived_baseline_difference=baseline_error)
    if any(v >= TOL for v in checks.values()):
        raise ArithmeticError(checks)
    metrics = dict(paper='doi:10.1103/PhysRevA.72.032333', scope='Fig. 3B, all eight points; two decay conventions',
                   steps=STEPS, numerical_tolerance=TOL, dependency_sha256=hashes,
                   diagnostics=checks, comparisons=rows,
                   passes={model: {k: sum(r[k+'_passed'] for r in rows if r['model']==model)
                            for k in ('baseline', 'conditional_input', 'conditional_trace', 'branch_normalized_trace')}
                           for model in ('printed', 'half')})
    return metrics, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    metrics, rows = compute()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, sort_keys=True, allow_nan=False)+'\n')
    with (args.output.parent/'comparison.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
