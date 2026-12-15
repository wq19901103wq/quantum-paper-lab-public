"""Continuous-time quantum jumps, with a fixed time window in units of 1/gamma."""

import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from boozer_modes import Model, GROUPS

BURN = 1024
WINDOW = 16384
TRIALS = 16
PUMPS = (0.17, 0.83)


def jump(model, k, psi, rng):
    # P(no jump up to t) equals the squared norm under the non-Hermitian drift.
    eig, v, w = model.spectra[k]
    coeff = w @ psi
    target = 1 - rng.random()

    def evolved(t):
        return v @ (np.exp(t * eig) * coeff)

    def residual(t):
        y = evolved(t)
        return np.vdot(y, y).real - target

    stop = 1.0
    while residual(stop) > 0:
        stop *= 4
    dt = brentq(residual, 0.0, stop, xtol=1e-11)
    state = evolved(dt)
    possible = model.channels[k]
    norms = []
    vectors = []
    for _, _, src, _, scale in possible:
        vec = scale * state[src]
        vectors.append(vec)
        norms.append(np.vdot(vec, vec).real)
    cumulative = np.cumsum(norms)
    chosen = np.searchsorted(cumulative, rng.random() * cumulative[-1], side="right")
    dest, channel, _, dst, _ = possible[chosen]
    out = np.zeros(len(GROUPS[dest]), complex)
    out[dst] = vectors[chosen] / np.sqrt(norms[chosen])
    return dt, dest, out, channel


def trajectory(model, seed):
    rng = np.random.default_rng(seed)
    k = 1
    psi = np.zeros(len(GROUPS[k]), complex)
    psi[np.searchsorted(GROUPS[k], 3 * 9)] = 1  # g3,m=0 and vacuum
    time = 0.0
    counts = [0] * 14
    while time < BURN + WINDOW:
        dt, k, psi, channel = jump(model, k, psi, rng)
        time += dt
        if BURN <= time < BURN + WINDOW:
            counts[channel] += 1
    return counts


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--output", required=True, type=Path)
    path = arg.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["x", "seed", "burn", "window", "a", "b"]
            + [
                f"g{g}e{e}_q{q}"
                for g, e in ((3, 3), (4, 3), (4, 4), (3, 4))
                for q in (-1, 0, 1)
            ]
        )
        for i, x in enumerate(PUMPS):
            model = Model(x)
            for j in range(TRIALS):
                seed = 2026121600 + i * TRIALS + j
                counts = trajectory(model, seed)
                writer.writerow([x, seed, BURN, WINDOW, *counts])
                f.flush()
