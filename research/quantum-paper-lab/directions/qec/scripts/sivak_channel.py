"""Fig. 5b: cover continuous channel-tagged noise parameters using a d=7 start bound."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path

import numpy as np
from scipy.stats import beta

from sivak_bound import parity
from sivak_joint import setup
from sivak_paired import records, tagged
from sivak_scaling import DISTANCES, write_csv
from sivak_shared import multiplicities

A, B, M = (np.linspace(0, x, n+1) for x, n in ((.01, 25), (.01, 20), (3., 60)))
GRID = np.stack(np.meshgrid(A, B, M, indexing='ij'), axis=-1)
CORNERS = np.array(list(product((0, 1), repeat=3)))
SHOTS = 16384


def axis(env, extra):
    """Sum each channel's independent contributions to x. Keep fixed support at zero."""
    v, example, i, j = multiplicities(env, 'channel')
    index = np.array([int(r[0]) for r in example])
    x = np.zeros(GRID.shape[:-1])
    for power, bases, single in [(i, A, True), (j, B, False)]:
        part = np.zeros((len(bases), len(M)))
        for k in np.unique(power[power > 0]):
            n = np.bincount(index[power == k], minlength=env.n)
            rates = bases[:, None, None] + M[:, None]*extra[n > 0]
            part += parity(rates, rates, k if single else 0, 0 if single else k) @ n[n > 0]
        x += part[:, None] if single else part[None, :]
    x /= len(example)
    err = 0.
    for pos in [(2, 4, 40), (-1, -1, -1)]:
        a, b, m = GRID[pos]
        rates = np.where(np.arange(env.n) < 2*env.d**2-1, a, b) + m*extra
        actual = records(v.noisy(rates))
        if len(actual) != len(example) or any(t[:2] != u[:2] for t, u in zip(actual, example)):
            raise ValueError('Channel support changed')
        err = max(err, abs(np.mean([p for _, _, p in actual])-x[pos]),
                  max(abs(parity(rates[index], rates[index], i, j)-[p for _, _, p in actual])))
    if err > 1e-12 or any((np.diff(x, axis=k) < 0).any() for k in range(3)):
        raise ValueError('Failed channel comparison')
    return x, err


def cover():
    keep = np.ones(tuple(n-1 for n in GRID.shape[:3]), dtype=bool)
    checks = []
    for d in DISTANCES:
        env, extra, start, end = setup(d)
        x, err = axis(env, extra)
        if x[0, 0, -1] <= 1.05*start.physical + 1e-12 or min(extra) <= 0:
            raise ValueError('Reconsider upper bound for m')
        keep &= x[:-1, :-1, :1] <= 1.05*end.physical+1e-12
        keep &= x[:-1, :-1, :-1] <= 1.05*start.physical+1e-12
        keep &= x[1:, 1:, 1:] >= .95*start.physical-1e-12
        checks.append(dict(d=d, x0=start.physical, x500=end.physical, x_at_m3=x[0, 0, -1],
                           max_error=err, remaining=int(keep.sum())))
        print('axis', checks[-1], flush=True)
    return np.argwhere(keep), checks


def load_memory():
    env, extra, start, _ = setup(7)
    single = np.arange(env.n) < 2*env.d**2-1
    return env, np.array([single, ~single, extra]), start.ler


def sample(block):
    env, effects, _ = load_memory()
    rows = []
    for idx, (a, b, m) in block:
        seed = 63000000+idx
        sampler = env.noisy(np.array([a, b, m]) @ effects).compile_detector_sampler(seed=seed)
        det, obs = sampler.sample(SHOTS, separate_observables=True, bit_packed=True)
        pred = env.decoder.decode_batch(det, bit_packed_shots=True)
        if pred.shape != obs.shape or obs.shape != (SHOTS, 1):
            raise ValueError('Expected one observable')
        k = np.count_nonzero(obs != pred)
        rows.append(dict(vertex=idx, a=a, b=b, m=m, seed=seed, shots=SHOTS, failures=k, f=k/SHOTS))
    return rows


def interpolation(env, effects, low, high):
    sites = np.zeros(env.n, dtype=int)
    for op in tagged(env, 'channel').noisy(effects[2]).flattened():
        if op.name in ('DEPOLARIZE1', 'DEPOLARIZE2'):
            sites[int(op.tag)] += len(op.targets_copy())//int(op.name[-1])
    p = low @ effects
    if p.min() <= 0 or (high @ effects).max() >= .5 or min(sites) <= 0:
        raise ValueError('Check Bernoulli curvature assumptions')
    # For affine p per independent site, |f_tt| <= sum p_t^2 / (p(1-p)).
    curvature = (sites/(p*(1-p))) @ (effects**2).T
    return ((high-low)**2*curvature).sum(axis=1)/8, sites


def run(out, workers):
    out.mkdir(exist_ok=True, parents=True)
    cells, checks = cover()
    write_csv(out/'channel_axes.csv', checks)
    coords, index = np.unique((cells[:, None]+CORNERS).reshape(-1, 3), axis=0, return_inverse=True)
    vertices = GRID[tuple(coords.T)]
    corners = index.reshape(-1, 8)
    low, high = vertices[corners[:, 0]], vertices[corners[:, -1]]
    env, effects, paper = load_memory()
    error, sites = interpolation(env, effects, low, high)
    print('boxes, vertices, max error', len(cells), len(vertices), max(error), flush=True)
    jobs = list(enumerate(vertices))
    with ProcessPoolExecutor(workers) as pool:
        rows = sorted([r for group in pool.map(sample, [jobs[i::workers] for i in range(workers)])
                       for r in group], key=lambda r: r['vertex'])
    k = np.array([r['failures'] for r in rows])
    if min(k) < 25:
        raise ValueError('Too few observed failures')
    bounds = beta.ppf(.01/len(k), k, SHOTS-k+1)
    write_csv(out/'channel_vertices.csv', [dict(r, lower=b) for r, b in zip(rows, bounds)])
    limiting = corners[np.arange(len(cells)), bounds[corners].argmin(axis=1)]
    lower = bounds[limiting]-error-1e-12
    write_csv(out/'channel_boxes.csv', [dict(a=a, b=b, m=m, a_hi=u, b_hi=v, m_hi=w,
              vertex=j, f_lower=bounds[j], allowance=e, lower=f)
              for (a,b,m), (u,v,w), j,e,f in zip(low, high, limiting, error, lower)])
    summary = dict(d=7, sites=int(sites.sum()), boxes=len(cells), vertices=len(k),
                   shots=len(k)*SHOTS, min_observed=min(k)/SHOTS, min_vertex_lower=min(bounds),
                   max_allowance=max(error), f_lower=min(lower), paper_L=paper,
                   f_limit=12*paper, relative_L_lower=min(lower)/(10*paper)-1,
                   excluded=bool(min(lower)>12*paper))
    (out/'channel.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(summary)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    run(args.out, args.workers)
