"""Bound the terminal ratio of expected rewards for both Fig. 5a drift conventions."""
import argparse
import csv
import json
from math import erf, exp, log, pi, sqrt
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
import torch

from mot import GAMMA_MHZ, ImageGenerator, MOT
from mot_adaptation import GENERATOR, N, digest, policy, rollout, verify
from mot_limits import FAST, LAST, MODES, RESULTS, TAIL, deployment, load_paper, write

SEED, BATCHES = 2026122602, 8
OUT = RESULTS/'mot-expectation-20261226'


def samples():
    rng = np.random.default_rng(SEED)
    for _ in range(BATCHES):
        yield rng.uniform(-5, 10, N), rng.normal(1, .2, (N, 25))


def infer(data, out):
    """Evaluate only the original two zero-drift policies, with fresh environment draws."""
    path = data/'MOT_fluo_img_generator.h5'
    if digest(path) != GENERATOR:
        raise ValueError('Wrong generator')
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    env = MOT(data, ImageGenerator(path), SEED)
    hashes = {}
    known = json.loads((RESULTS/'mot-adaptation-20261226/checkpoints.json').read_text())
    for mode in MODES:
        base = deployment(mode, '0')
        actor = policy(base, mode, '0', hashes)
        if known[base.name] != hashes[base.name]:
            raise ValueError('Zero-drift checkpoint changed')
        batches = []
        for u, noise in samples():
            offsets = u if mode == 'add' else np.zeros_like(u)
            batches.append(rollout(env, actor, offsets, noise))
            print(mode, len(batches)*N, flush=True)
        np.savez_compressed(out/(mode+'.npz'), values=np.array(batches))


def drift_interval(rate):
    """Include both the legend and integer-MHz readings over all 17 episodes."""
    speed = abs(float(rate))
    if str(speed) not in FAST and speed != .33:
        raise ValueError('Expected a nonzero Fig. 5a drift')
    if speed == .33:
        lo, hi = 2*(LAST-TAIL+1-30000)/10000, .33*GAMMA_MHZ*(LAST-30000)/10000
    else:
        lo, hi = 30., 5*GAMMA_MHZ
    return (lo, hi) if float(rate) > 0 else (-hi, -lo)


def absolute_normal():
    """E|G| for the loading multiplier G distributed as N(1, 0.2 squared)."""
    return .2*sqrt(2/pi)*exp(-12.5)+erf(5/sqrt(2))


def envelope(env):
    """Bound any policy over a closed interval of offsets, relaxing joint attainability."""
    spline = CubicSpline(env.det_L[::-1], env.L_exp[::-1])
    stationary = spline.derivative().roots(extrapolate=False)
    magnitude = absolute_normal()

    def bound(start, stop):
        if start > stop:
            raise ValueError('Reversed interval')
        low, high = start-50, min(stop, -2.5)
        if low >= high:
            return 0.
        left, right = max(low, min(env.det_L)), min(high, max(env.det_L))
        if left > right:
            return 0.
        roots = stationary[(stationary > left) & (stationary < right)]
        amplitude = max(abs(spline(np.r_[left, right, roots])))
        knots = env.det_T[(env.det_T > low) & (env.det_T < high)]
        coldest = min(map(env.temperature, np.r_[low, high, knots]))
        return float(amplitude*magnitude/coldest)
    return bound


def upper(bound, mode, limits, cells):
    lo, hi = limits
    if mode == 'replace':
        return bound(lo, hi)
    if mode != 'add' or cells < 1:
        raise ValueError('Unknown offset law or invalid partition')
    edges = np.linspace(-5, 10, cells+1)
    return float(np.mean([bound(lo+a, hi+b) for a, b in zip(edges, edges[1:])]))


def lower(rewards):
    """A lower confidence bound for the uncapped mean via a bounded observable."""
    if not np.isfinite(rewards).all() or min(rewards) < 0:
        raise ValueError('Invalid rewards')
    capped = float(np.minimum(10, rewards).mean())
    penalty = 10*sqrt(log(1/.025)/(2*len(rewards)))
    return dict(mean=float(rewards.mean()), capped_mean=capped, count=len(rewards),
                clipped=int(sum(rewards > 10)), penalty=penalty, lower=max(0., capped-penalty))


def evaluate(data, archive, out):
    env = MOT(data, None)
    env.observe = lambda: None
    bound = envelope(env)
    paper = load_paper(RESULTS/'mot-fig5a-20261211/drift-and-paper-curves.csv')
    controls, rows = {}, []
    for mode in MODES:
        with np.load(archive/(mode+'.npz'), allow_pickle=False) as saved:
            values = saved['values']
        measured, errors = [], []
        for batch, (u, noise) in zip(values, samples(), strict=True):
            offsets = u if mode == 'add' else np.zeros_like(u)
            rewards, err = verify(env, batch, offsets, noise)
            measured.extend(rewards)
            errors.append(err)
        controls[mode] = lower(np.array(measured)) | dict(replay_error=max(errors))
        denom = controls[mode]['lower']
        for rate in ('0.33', '-0.33', *FAST):
            interval = drift_interval(rate)
            target = paper[rate][LAST]/paper['0.0'][LAST]
            coarse, fine = [upper(bound, mode, interval, k) for k in (150, 1500)]
            if fine > coarse+1e-10:
                raise ValueError('Upper bound increased with refinement')
            ratio = fine/denom if denom > 0 else None
            rows.append(dict(mode=mode, rate=float(rate), low_MHz=interval[0], high_MHz=interval[1],
                             coarse=coarse, upper=fine, zero_lower=denom, ratio_upper=ratio,
                             paper=target, difference=None if ratio is None else ratio-target,
                             below_paper=ratio is not None and ratio < target,
                             below_zero=ratio is not None and ratio < 1))
    with (out/'bounds.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    write(out/'metrics.json', dict(status='passed', paper_reproduced=False, seed=SEED,
                                   absolute_normal=absolute_normal(), rate_inferred=2/GAMMA_MHZ,
                                   controls=controls, bounds=rows))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--infer', action='store_true', help='requires trusted local zero-drift policies')
    args = p.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    data = args.source/'exp_MOT_dataset/FluoImgs7_results'
    if args.infer:
        infer(data, args.out)
    evaluate(data, args.out if args.infer else OUT, args.out)
