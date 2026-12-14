#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Duan & Kimble quant-ph/0309187v1 Fig. 2 -- independent recalculation on a
discrete field-time grid (cpf = cavity phase flip).

Single-excitation model (kappa = 1, Delta = 0), amplitudes as in the paper:

    c'(t) = -c(t)/2 - i g e(t) - f(t)     cavity amplitude
    e'(t) = -a gamma_s e(t) - i g c(t)    atomic excited amplitude
    out(t) = f(t) + c(t)                  reflected field

Input pulse: f(t) = N exp(-((t - T/2)/(T/5))^2) on [0, T], zero outside,
normalised so int_0^T |f|^2 dt = 1, with c(0) = e(0) = 0.  The cavity still
emits after the pulse, so the grid is continued to T + tail and that trailing
wave is included in every norm and overlap (stored energy at the end ~ 0).

Numerics: second-order symmetric operator split (Strang, no RK4).  One bin of
length dt advances the pair (c, e) as

    half atom-cavity rotation (unitary beam splitter, angle g dt / 2)
    exact cavity decay + resonant input drive
    excited-state decay (spontaneous loss accumulated on the spot)
    half atom-cavity rotation

so the energy balance up to splitting and quadrature errors is: input = output + spontaneous loss + stored.

Reported per row (a, T, g, gamma): F and Ps

    F  = |(2 - <f|empty_norm> + <f|coupled_norm>)/4|^2
    Ps = 1 - ||coupled output||^2        (total loss, tail included)
with <f|g_norm> = <f|g>/||g|| and the output of the empty (g = 0) and coupled
(g > 0) branches taken over the full horizon [0, T + tail].

Output: fine-grid values in a JSON array on stdout with one object per line.  22 rows
(a in {1, 0.5}); Fig. 2b: T = 100, 120, 150, 180, 240, g = 3, gamma = 1;
Fig. 2c: T = 120, gamma = 1, g = 2..6;  experimental row:
T = 120, gamma = 5.2/8, g = 25/8 (Pe = Ps/4 by the paper's circuit average).
Two resolutions (BASE_N, FINE_N) are run; the per-row convergence fields dF,
dPs = |value(fine) - value(base)| are added.  Standard library only.
"""

import json
import math
import sys

TAIL = 40.0                     # trailing-wave horizon after t = T (1/kappa)
BASE_N = 32000                  # base resolution: bins over the pulse interval
FINE_N = 64000                  # fine resolution for the convergence check

TS_B = (100.0, 120.0, 150.0, 180.0, 240.0)        # Fig. 2b kappa*T
GS_C = (2.0, 3.0, 4.0, 5.0, 6.0)                  # Fig. 2c g/kappa, at kT=120
GAM_EXP = 5.2 / 8.0
G_EXP = 25.0 / 8.0
AS = (1.0, 0.5)


def gauss_env(t, T):
    w = T / 5.0
    return math.exp(-((t - T / 2.0) / w) ** 2)


def pulse(T, N):
    """Normalised input samples on the integer grid t_k = k dt, k = 0..N.

    Trapezoid rule over [0, T] so sum |f|^2 dt = 1.  Returns (dt, f, n_inv)
    where n_inv is the multiplicative normalisation factor of the unnormalised
    envelope (used to evaluate f at mid-bin times for the drive)."""
    dt = T / N
    f = [gauss_env(k * dt, T) for k in range(N + 1)]
    s = sum((1.0 if k in (0, N) else 2.0) * f[k] * f[k] for k in range(N + 1))
    n_inv = 1.0 / math.sqrt(s * dt / 2.0)
    return dt, [x * n_inv for x in f], n_inv


def branch(T, g, gamma_s, a, N, tail=TAIL):
    """One reflection branch (empty g = 0, or coupled g > 0).

    Returns the integrated output energy, the accumulated spontaneous-emission
    loss, the residual stored energy and the complex overlap <f | out>."""
    dt, f, n_inv = pulse(T, N)
    n_tail = int(math.ceil(tail / dt))
    M = N + n_tail                     # full horizon length in bins

    def f_amp(t):
        return gauss_env(t, T) * n_inv if (0.0 <= t <= T) else 0.0

    c = 0.0j
    e = 0.0j
    cos_h = math.cos(0.5 * g * dt)
    sin_h = math.sin(0.5 * g * dt)
    dec_c = math.exp(-0.5 * dt)                 # cavity amplitude decay
    dec_e = math.exp(-a * gamma_s * dt)         # atomic amplitude decay
    drive = 2.0 * (1.0 - dec_c)                 # int_0^dt exp(-s/2) ds
    em_fac = 1.0 - dec_e * dec_e                # spontaneous energy in one bin

    out = [complex(f[0], 0.0) + c]
    loss = 0.0
    for k in range(M):
        f_mid = f_amp((k + 0.5) * dt)
        # half rotation (unitary atom-cavity beam-splitter)
        c, e = cos_h * c - 1j * sin_h * e, cos_h * e - 1j * sin_h * c
        # cavity decay + resonant input drive
        c = dec_c * c - drive * f_mid
        # excited-state decay
        loss += (e.real * e.real + e.imag * e.imag) * em_fac
        e = dec_e * e
        # half rotation
        c, e = cos_h * c - 1j * sin_h * e, cos_h * e - 1j * sin_h * c
        f_v = f[k + 1] if k + 1 <= N else 0.0
        out.append(complex(f_v, 0.0) + c)

    def integ(seq):
        return dt * (sum(seq) - (seq[0] + seq[-1]) / 2)

    # The drive stops at T. The first tail trapezoid starts at c(T),
    # whereas the last driven one ends at f(T) + c(T).
    out_en = integ([abs(z)**2 for z in out[:N+1]])
    if M > N:
        out_en += integ([abs(out[N]-f[N])**2] + [abs(z)**2 for z in out[N+1:]])
    ov = integ([x*z for x, z in zip(f, out)])
    stored = abs(c) * abs(c) + abs(e) * abs(e)
    return {"out_en": out_en, "loss": loss, "stored": stored,
            "ov": ov}


def metrics(T, g, gamma_s, a, N, cache):
    """Fidelity F and coupled-branch loss Ps for one (a, T, g, gamma) row.

    cache: {T: empty-branch result}; the empty branch is independent of g and a
    (e stays zero when g = 0), so it is reused for all rows with the same T."""
    empty = cache.get(T)
    if empty is None:
        empty = branch(T, 0.0, gamma_s, a, N)
        cache[T] = empty
    coup = branch(T, g, gamma_s, a, N)
    n0 = math.sqrt(empty["out_en"])
    n1 = math.sqrt(coup["out_en"])
    a0n = empty["ov"] / n0
    a1n = coup["ov"] / n1
    F = abs(0.25 * (2.0 - a0n + a1n)) ** 2
    Ps = 1.0 - coup["out_en"] - coup["stored"]
    resid = 1.0 - coup["out_en"] - coup["loss"] - coup["stored"]
    return F, Ps, resid


def rows_config():
    """The 22 (a, T, g, gamma) configurations (11 per value of a)."""
    out = []
    for a in AS:
        for T in TS_B:
            out.append((a, T, 3.0, 1.0))          # Fig. 2b
        for g in GS_C:
            out.append((a, 120.0, g, 1.0))        # Fig. 2c
        out.append((a, 120.0, G_EXP, GAM_EXP))    # experimental (Pe = Ps/4)
    return out


def compute():
    """Base and fine resolution over all 22 rows; returns rows, max dF, max dPs."""
    cbase, cfine = {}, {}
    rows = []
    max_dF = max_dPs = 0.0
    for (a, T, g, gamma) in rows_config():
        Fb, Psb, rb = metrics(T, g, gamma, a, BASE_N, cbase)
        Ff, Psf, rf = metrics(T, g, gamma, a, FINE_N, cfine)
        dF = abs(Ff - Fb)
        dPs = abs(Psf - Psb)
        if dF > max_dF:
            max_dF = dF
        if dPs > max_dPs:
            max_dPs = dPs
        rows.append({"a": a, "T": T, "g": g, "gamma": gamma,
                     "F": float(Ff), "Ps": float(Psf),
                     "dF": float(dF), "dPs": float(dPs)})
    return rows, max_dF, max_dPs


def main():
    rows, mdF, mdPs = compute()
    print("[")
    for i, r in enumerate(rows):
        print(json.dumps(r) + ("," if i < len(rows) - 1 else ""))
    print("]")
    sys.stderr.write(
        "cpf_bins: BASE_N=%d FINE_N=%d  max|dF|=%.2e max|dPs|=%.2e\n"
        % (BASE_N, FINE_N, mdF, mdPs))


if __name__ == "__main__":
    main()
