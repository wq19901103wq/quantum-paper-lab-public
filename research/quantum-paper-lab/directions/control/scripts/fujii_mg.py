"""Closed-loop Mackey–Glass task, Fujii & Nakajima v2, Appendix A3."""
import argparse
import csv
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from fujii_narma import SEED, RCOND, hamiltonian, nmse, two_digit_limit

WASH, TRAIN, TEST, V = 1000, 10000, 2000, 10
# delay, case, N, tau*Delta, noise half-width, Table II, Fig. 13
CASES = ((16, 1, 6, 3, 1e-4, .0047, None),
         (16, 2, 7, 2, 1e-4, .0039, None),
         (17, 1, 6, 3, 1e-4, .16, .0022),
         (17, 2, 7, 3, 1e-4, .025, .0071),
         (17, 3, 7, 4, 1e-5, .049, .0022),
         (17, 4, 7, 2, 1e-5, .017, .0029))


def euler(delay, steps):
    if delay < 1:
        raise ValueError("positive delay required")
    lag = 10 * delay
    x = [1.2] * (lag + 1)
    for i in range(steps):
        z = x[i]
        x.append(x[-1] + .1 * (.2 * z / (1 + z**10) - .1 * x[-1]))
    return np.array(x[lag:])


def target(delay, train=TRAIN, test=TEST):
    x = euler(delay, 10*(WASH+train+test))[10*WASH::10]
    lo, hi = x[:train+1].min(), x[:train+1].max()
    return (x-lo)/(hi-lo), (lo, hi)


class Reservoir:
    """Retain the reduced state after each step. Evaluate substep projectors in advance."""
    def __init__(self, h, tau, nodes):
        dim = h.shape[0]
        n, d = dim.bit_length()-1, dim//2
        values, vectors = np.linalg.eigh(h)
        obs = []
        for j in range(1, nodes+1):
            u = (vectors * np.exp(-1j * values * (tau*j/nodes))) @ vectors.T
            for bit in reversed(range(n)):
                rows = u[np.arange(dim) & (1 << bit) == 0]
                p = rows.conj().T @ rows
                # Tr(P rho) contracts P.T with rho, retaining input coherence.
                obs.extend([p[:d, :d].T, p[d:, d:].T, (p[:d, d:]+p[d:, :d]).T])
        self.obs = np.ascontiguousarray(np.asarray(obs).reshape(-1, d*d))
        self.k0, self.k1 = u[:, :d].reshape(2, d, d), u[:, d:].reshape(2, d, d)
        self.initial = np.zeros((d, d), complex)
        self.initial[0, 0] = 1

    def step(self, rho, s):
        a, b = math.sqrt(1-s), math.sqrt(s)
        f = (self.obs @ rho.ravel()).real.reshape(-1, 3)
        features = (1-s)*f[:, 0] + s*f[:, 1] + a*b*f[:, 2]
        k = a*self.k0 + b*self.k1
        return (k @ rho @ k.conj().transpose(0, 2, 1)).sum(axis=0), features


def fit(res, y, sigma, seed):
    rho = res.initial
    features = []
    for s in y[:-1]:
        rho, row = res.step(rho, s)
        features.append(row)
    x = np.array(features)
    x += np.random.default_rng(seed).uniform(-sigma, sigma, x.shape)
    w = np.linalg.lstsq(np.column_stack([x, np.ones(len(x))]), y[1:], rcond=RCOND)[0]
    return rho, row, w


def closed_loop(res, rho, last, w, steps):
    y = np.empty(steps+1)
    y[0] = last @ w[:-1] + w[-1]
    for i in range(steps):
        rho, row = res.step(rho, min(max(y[i], 0.), 1.))
        y[i+1] = row @ w[:-1] + w[-1]
    if not np.isfinite(y).all():
        raise ArithmeticError("nonfinite trajectory")
    return y


def boundary(y):
    bad = np.flatnonzero((y[:-1] < 0) | (y[:-1] > 1))
    return dict(projections=len(bad), first_step=TRAIN+1+int(bad[0]) if len(bad) else None,
                min_input=float(y[:-1].min()), max_input=float(y[:-1].max()))


def divergence(a, b):
    windows = np.lib.stride_tricks.sliding_window_view(a-b, 17)
    d = np.linalg.norm(windows, axis=1)
    return d, (math.log(d[500])-math.log(d[0]))/500 if min(d[0], d[500]) > 0 else None


def run(case):
    delay, index, n, tau, sigma, paper, exponent = case
    seed = SEED + 10*delay + index
    y, scale = target(delay)
    truth = y[TRAIN+1:]
    h, _ = hamiltonian(np.random.default_rng(SEED), n)
    res = Reservoir(h, tau, V)
    rho, last, w = fit(res, y[:TRAIN+1], sigma, seed)
    series = closed_loop(res, rho, last, w, TEST)
    pred = series[1:]
    error = nmse(pred-truth, truth)
    limit = two_digit_limit(paper)
    mask = boundary(series)
    row = dict(delay=delay, case=index, qubits=n, tau=tau, sigma=sigma, nodes=V,
               paper=paper, nmse=error, delta=error-paper, limit=limit, **mask,
               matched=abs(error-paper) <= limit and mask["projections"] == 0,
               first200_nmse=nmse(pred[:200]-truth[:200], truth[:200]),
               scale=scale, last_readout=series[0], weight_norm=float(np.linalg.norm(w)))
    data = dict(target=truth, output=pred)
    if exponent is not None:
        change = np.random.default_rng(seed+1000).uniform(-1e-8, 1e-8, last.shape)
        perturbed = closed_loop(res, rho, last+change, w, TEST)
        d, value = divergence(pred, perturbed[1:])
        row.update(perturbed=boundary(perturbed), lambda_paper=exponent, lambda_local=value,
                   lambda_delta=value-exponent if value is not None else None, d0=d[0], d500=d[500])
        data.update(perturbed=perturbed[1:])
    print(delay, index, error, mask, flush=True)
    return row, data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    out = args.output.parent if args.output.name == "metrics.json" else args.output
    out.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(args.workers) as pool:
        runs = list(pool.map(run, CASES))
    rows = [r for r, _ in runs]
    data = {"step": np.arange(TRAIN+1, TRAIN+TEST+1)}
    for row, trace in runs:
        for key, a in trace.items():
            data[f"mg{row['delay']}_{row['case']}_{key}"] = a
    with (out/"trajectories.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(data)
        writer.writerows(zip(*data.values(), strict=True))
    summary = dict(train=TRAIN, test=TEST, washout=WASH, cases=rows,
                   matches=sum(r["matched"] for r in rows), paper_reproduced=False)
    (out/"metrics.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
