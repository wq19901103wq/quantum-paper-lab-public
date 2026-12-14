"""Duan, Wang & Kimble, PRA 72, 032333 (2005), Fig. 3D.

Input: supplied p3 Eqs. (1,2), kappa=gamma_s=1. No training.
The unpublished phases are a seeded diagnostic ensemble, not author data.
Only spontaneous loss is averaged; output plus final excitation is used solely
for energy balance. RK4 integrates both amplitudes and energy quadratures.
Run from directions/control: python3 -B -m scripts.neutral_motion --a 1
"""

import argparse
import json
import math
import random

import numpy as np


def _evolve(a, dt, phases, T=210.0):
    """Return loss and energy residual arrays [static + samples, 32 subsets].

    Subset bit i activates atom i. Row zero is static, all other rows move.
    All time intervals end exactly at T; dt is the maximum step size.
    """
    steps = math.ceil(T / dt)
    h = T / steps
    mask = ((np.arange(32)[:, None] >> np.arange(5)) & 1).astype(float)
    phase = np.asarray(phases, dtype=float).reshape(-1, 5)
    y = np.zeros((len(phase) + 1, 32, 8))
    # slots: cavity, five atomic amplitudes, spontaneous loss, output energy.
    width = T / 5
    norm = math.sqrt(width * math.sqrt(math.pi / 2) * math.erf(5 / math.sqrt(2)))

    def rhs(t, state):
        f = math.exp(-((t - T / 2) / width) ** 2) / norm
        g = np.empty((len(phase) + 1, 5))
        g[0] = 3.0
        g[1:] = 3.0 + np.sin(t / 6 + phase)
        coupling = g[:, None, :] * mask[None, :, :]
        c, b = state[:, :, 0], state[:, :, 1:6]
        result = np.empty_like(state)
        result[:, :, 0] = -c / 2 - np.sum(coupling * b, axis=2) - f
        result[:, :, 1:6] = coupling * c[:, :, None] - a * b
        result[:, :, 6] = 2 * a * np.sum(b * b, axis=2)
        result[:, :, 7] = (f + c) ** 2
        return result

    for j in range(steps):
        t = j * h
        k1 = rhs(t, y)
        k2 = rhs(t + h / 2, y + h * k1 / 2)
        k3 = rhs(t + h / 2, y + h * k2 / 2)
        k4 = rhs(t + h, y + h * k3)
        y += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    remainder = np.sum(y[:, :, :6] ** 2, axis=2)
    return y[:, :, 6], y[:, :, 6] + y[:, :, 7] + remainder - 1


def simulate(a, dt, samples=32, seed=505054):
    """Return JSON-compatible N=2..5 loss summaries at T=210.

    balance is the maximum absolute final energy residual across static and
    moving branches, including the cavity and atomic excitation at T.
    Each moving entry averages all 2**N branches with equal weight.
    a=1 is the supplied paper convention; a=0.5 is diagnostic only.
    """
    if not math.isfinite(a) or a < 0:
        raise ValueError('a must be finite and nonnegative')
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError('dt must be finite and positive')
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 1:
        raise ValueError('samples must be a positive integer')
    rng = random.Random(seed)
    phases = [[rng.uniform(0, 2 * math.pi) for _ in range(5)]
              for _ in range(samples)]
    losses, residuals = _evolve(a, dt, phases)
    return {n: {'static': float(np.mean(losses[0, :2**n])),
                'moving': np.mean(losses[1:, :2**n], axis=1).tolist(),
                'balance': float(np.max(np.abs(residuals[:, :2**n])))}
            for n in range(2, 6)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--a', type=float, default=1.0)
    parser.add_argument('--dt', type=float, default=0.025)
    parser.add_argument('--samples', type=int, default=32)
    parser.add_argument('--seed', type=int, default=505054)
    args = parser.parse_args()
    print(json.dumps(simulate(args.a, args.dt, args.samples, args.seed), indent=2))
