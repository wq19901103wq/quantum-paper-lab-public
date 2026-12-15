"""AlphaQubit measurement simulation for Extended Data Fig. 2a (no decoder training)."""
import argparse
import csv
from functools import lru_cache
import json
from math import erf, exp, fsum, log10, pi, sqrt
from pathlib import Path
from random import Random
from statistics import median

REFERENCE = Path(__file__).resolve().parents[1]/'results/alpha-readout-20261215/reference.csv'
SNR, T = 10., .01
PRIOR = (.4975, .4975, .005)
SEED, SHOTS = 20261215, 200_000
SIGMA = 1/sqrt(2*SNR)
# Half of each stroke, in axis units.
LOG_TOL = .611/2 / ((136.028378-70.464565)/5)
PROB_TOL = .408/2 / (65.368733*.998785)


def gaussian(x):
    return sqrt(SNR/pi)*exp(-SNR*x*x)


def analytic(z, state):
    if not state:
        return gaussian(z)
    x, t = z-(state-1), state*T
    u = x-t/(2*SNR)
    decay = .5*t*exp(-t*(x-t/(4*SNR)))*(erf(sqrt(SNR)*u)+erf(sqrt(SNR)*(1-u)))
    return decay + exp(-t)*gaussian(x-1)


@lru_cache(maxsize=4096)
def density(z, state, n=512):
    """Average the Gaussian over the jump time, including survival to readout."""
    if state == 0:
        return gaussian(z)
    if n <= 0 or n % 2:
        raise ValueError('Simpson integration needs an even number of intervals')
    rate = T*state
    x = z-(state-1)
    def weighted(i):
        u = i/n
        w = 1 if i in (0, n) else 4 if i % 2 else 2
        return w*rate*exp(-rate*u)*gaussian(x-u)
    return exp(-rate)*gaussian(x-1) + fsum(map(weighted, range(n+1)))/(3*n)


def posterior(z, prior=PRIOR):
    a, b, c = (w*density(z, s) for s, w in enumerate(prior))
    return (a/(a+b+c), b/(a+b+c), c/(a+b+c)), b/(a+b)


def sample(rng, state):
    def draw():
        center = state-1+min(1., rng.expovariate(state*T)) if state else 0.
        return rng.gauss(center, SIGMA)
    counts = [0]*102  # 100 bins of width .05, plus both overflow bins
    total = 0.
    for _ in range(SHOTS):
        z = draw()
        total += z
        counts[max(0, min(101, 1+int((z+1.5)//.05)))] += 1
    expectation = state-1+(1-exp(-state*T))/(state*T) if state else 0.
    return dict(state=state, counts=counts, mean=total/SHOTS, expected_mean=expectation,
                mean_error=total/SHOTS-expectation)


def diagnose(rows):
    """Infer leakage odds from plot interiors only. Keep the caption test unchanged."""
    inferred = {}
    for row in rows:
        z, p = float(row['z']), float(row['paper'])
        if row['quantity'] == 'posterior' and row['state'] == '2' and .1 < p < .9:
            a, b, c = (density(z, s) for s in range(3))
            inferred[z] = p*(a+b)/(p*(a+b)+2*(1-p)*c)
    tested, other = [], []
    for row in rows:
        z, s = float(row['z']), int(row['state'])
        row.update(diagnostic_value='', diagnostic_difference='', inferred_prior='')
        if row['quantity'] != 'posterior':
            continue
        prob = posterior(z, (.4995, .4995, .001))[0][s]
        delta = prob-float(row['paper'])
        row.update(diagnostic_value=prob, diagnostic_difference=delta,
                   inferred_prior=inferred.get(z, '') if s == 2 else '')
        tested.append(abs(delta) <= row['tolerance'])
        if z not in inferred:
            other.append(tested[-1])
    return dict(interior=len(inferred), min_prior=min(inferred.values()),
                median_prior=median(inferred.values()), max_prior=max(inferred.values()),
                candidate=.001, n=len(tested), passed=sum(tested),
                other_n=len(other), other_passed=sum(other),
                max_abs_error=max(abs(r['diagnostic_difference']) for r in rows
                                  if r['quantity'] == 'posterior'))


def simulate():
    rows, results = [], {}
    largest = 0.
    with REFERENCE.open(encoding='utf-8') as src:
        for row in csv.DictReader(src):
            z, state, paper = float(row['z']), int(row['state']), float(row['paper'])
            prob, post1 = posterior(z)
            for s in range(3):
                largest = max(largest, abs(density(z, s)-analytic(z, s)))
            if row['quantity'] == 'log10_density':
                local, tol = log10(density(z, state)), LOG_TOL
            else:
                local, tol = prob[state], PROB_TOL*(2 if state == 1 else 1)
            diff = local-paper
            ok = abs(diff) <= tol
            rows.append(dict(row, simulated=local, difference=diff, tolerance=tol,
                             passed=ok, conditional_post1=post1))
            key = f"{row['quantity']}_{state}"
            res = results.setdefault(key, dict(n=0, passed=0, max_abs_error=0., tolerance=tol))
            res['n'] += 1
            res['passed'] += ok
            res['max_abs_error'] = max(res['max_abs_error'], abs(diff))
    if len(rows) != 1218 or len(results) != 6:
        raise ValueError('Incomplete reference')
    rng = Random(SEED)
    metrics = dict(snr=SNR, t=T, priors=PRIOR, sigma=SIGMA, seed=SEED, shots_per_state=SHOTS,
                   bin_edges=[-1.5+i/20 for i in range(101)],
                   samples=[sample(rng, s) for s in range(3)], curves=results,
                   max_integral_error=largest, diagnostic=diagnose(rows), paper_reproduced=False,
                   all_curves_match=all(r['passed'] for r in rows) and largest <= 1e-10)
    return metrics, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    out = p.parse_args().output
    metrics, rows = simulate()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(metrics, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    with out.with_name('comparison.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(metrics['curves'], metrics['max_integral_error'])


if __name__ == '__main__':
    main()
