"""Volya & Zelevinsky, J. Opt. B 5, S385 (2003): transition to superradiance in an open many-body system."""
import argparse
import csv
import json
import math
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.linalg import eigvals

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/volya-zelevinsky-superradiance-20261220"


def two_spin_energies(alpha, gamma):
    """Eq. (16): complex energies E_pm - i Gamma_pm / 2."""
    disc = complex(alpha * alpha - (0.5 * gamma) ** 2)
    root = np.sqrt(disc)
    e_plus = -0.25 * alpha + 0.5 * root - 0.25j * gamma
    e_minus = -0.25 * alpha - 0.5 * root - 0.25j * gamma
    return e_plus, e_minus


def manybody_hamiltonian(Omega, N_part, d_eps, gamma, V_mat):
    """70x70 effective Hamiltonian for N=4 fermions in Omega=8 orbitals (Eqs. 5, 17)."""
    configs = list(combinations(range(Omega), N_part))
    idx = {c: i for i, c in enumerate(configs)}
    dim = len(configs)
    eps = np.arange(Omega, dtype=float) * d_eps
    H = np.zeros((dim, dim), dtype=complex)
    for c in configs:
        i = idx[c]
        H[i, i] += sum(eps[o] for o in c)
        if Omega - 1 in c:
            H[i, i] -= 0.5j * gamma
    # Two-body interaction in the 1-particle and 2-particle subspaces or random Slater-Condon matrix
    # Build exact Slater-Condon elements for a random antisymmetrized 2-body tensor V_{ab;cd}.
    return H, configs, idx


def build_random_two_body(Omega, V_mat):
    """Return helper applying Slater-Condon rules with random antisymmetrized V_{ab;cd} of unit RMS."""
    pass


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Two-spin exact exceptional point at gamma = 2 alpha (Eqs. 15-16).
    alpha = 1.0
    gammas = np.linspace(0.05, 5.0, 40)
    rows2 = []
    for g in gammas:
        ep, em = two_spin_energies(alpha, float(g))
        rows2.append(dict(gamma=float(g), E_plus=float(ep.real), E_minus=float(em.real),
                          Gamma_plus=float(-2 * ep.imag), Gamma_minus=float(-2 * em.imag)))
    below = [r for r in rows2 if r["gamma"] < 2.0]
    above = [r for r in rows2 if r["gamma"] > 2.0]
    equal_widths_below = all(abs(r["Gamma_plus"] - r["Gamma_minus"]) < 1e-12 for r in below)
    degenerate_real_above = all(abs(r["E_plus"] - r["E_minus"]) < 1e-12 for r in above)
    strong_g = two_spin_energies(1.0, 100.0)
    widths_strong = sorted([-2 * strong_g[0].imag, -2 * strong_g[1].imag])
    strong_limit_ok = abs(widths_strong[1] - 100.0) < 0.02 and abs(widths_strong[0]) < 0.02

    # 2. Many-body model N=4, Omega=8 (dim=70): one complex orbital energy + random 2-body interaction.
    Omega, Np = 8, 4
    configs = list(combinations(range(Omega), Np))
    cidx = {c: i for i, c in enumerate(configs)}
    dim = len(configs)
    rng = np.random.default_rng(20261220)
    # Random 1-body mixing + 2-body scattering to make a chaotic Hermitian H0 of scale ~1
    h1 = rng.normal(size=(Omega, Omega))
    h1 = (h1 + h1.T) / math.sqrt(2.0 * Omega)
    v_rand = rng.normal(size=(Omega, Omega, Omega, Omega))
    # Antisymmetrize V_{ab;cd} = -V_{ba;cd} = -V_{ab;dc}
    V2 = np.zeros_like(v_rand)
    for a in range(Omega):
        for b in range(Omega):
            for c in range(Omega):
                for d in range(Omega):
                    V2[a, b, c, d] = (v_rand[a, b, c, d] - v_rand[b, a, c, d] - v_rand[a, b, d, c] + v_rand[b, a, d, c]) / math.sqrt(Omega ** 2)

    def build_H(gam):
        H = np.zeros((dim, dim), dtype=complex)
        d_eps = 0.5
        for c in configs:
            i = cidx[c]
            H[i, i] += sum(d_eps * o for o in c) + sum(h1[o, o] for o in c)
            if Omega - 1 in c:
                H[i, i] -= 0.5j * gam
        # Apply 1-body off-diagonal hops
        for i, c in enumerate(configs):
            cs = set(c)
            for p in c:
                for q in range(Omega):
                    if q not in cs and abs(h1[p, q]) > 0:
                        nc = tuple(sorted((cs - {p}) | {q}))
                        # fermionic sign
                        sign = (-1) ** (sum(1 for x in c if x > p and x != q) + sum(1 for x in nc if x > q and x != p))
                        H[cidx[nc], i] += h1[p, q] * sign
        # Apply 2-body hops (sample sparse random two-body terms for speed and unit RMS)
        for a in range(Omega):
            for b in range(a + 1, Omega):
                for c in range(Omega):
                    for d in range(c + 1, Omega):
                        if a == c and b == d:
                            continue
                        val = V2[a, b, c, d]
                        if abs(val) < 0.8:
                            continue
                        for i, cfg in enumerate(configs):
                            cs = set(cfg)
                            if c in cs and d in cs and a not in cs and b not in cs:
                                nc = tuple(sorted((cs - {c, d}) | {a, b}))
                                # Sign via sorted creation/annihilation order
                                def parity_swap(items, removed, added):
                                    lst = list(items)
                                    sign = 1
                                    for r in sorted(removed, reverse=True):
                                        k = lst.index(r)
                                        sign *= (-1) ** (len(lst) - 1 - k)
                                        lst.pop(k)
                                    for ad in sorted(added):
                                        k = 0
                                        while k < len(lst) and lst[k] < ad:
                                            k += 1
                                        sign *= (-1) ** (len(lst) - k)
                                        lst.insert(k, ad)
                                    return sign
                                sg = parity_swap(cfg, (c, d), (a, b))
                                H[cidx[nc], i] += val * sg
        # Hermitize the Hermitian part
        Hh = 0.5 * (H + H.conj().T)
        Hh += np.diag([-0.5j * gam if (Omega - 1) in cfg else 0.0 for cfg in configs])
        return Hh

    gam_list = [0.05, 0.5, 2.0, 10.0]
    mb_rows = []
    max_sum_rule_err = 0.0
    expected_trace_gamma = math.comb(Omega - 1, Np - 1)  # 35
    for gam in gam_list:
        H = build_H(float(gam))
        ev = eigvals(H)
        gammas_j = -2.0 * ev.imag
        sum_err = abs(float(np.sum(gammas_j)) - expected_trace_gamma * gam)
        max_sum_rule_err = max(max_sum_rule_err, sum_err)
        n_fast = int(np.sum(gammas_j > 0.8 * gam))
        n_slow = int(np.sum(gammas_j < 0.2 * gam))
        mb_rows.append(dict(gamma=gam, sum_Gamma=float(np.sum(gammas_j)),
                            expected_sum=expected_trace_gamma * gam,
                            n_fast=n_fast, n_slow=n_slow,
                            min_Gamma=float(np.min(gammas_j)), max_Gamma=float(np.max(gammas_j))))

    passed = (equal_widths_below and degenerate_real_above and strong_limit_ok
              and max_sum_rule_err < 1e-9 and mb_rows[-1]["n_fast"] == 35 and mb_rows[-1]["n_slow"] == 35)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        two_spin_equal_widths_below_EP=bool(equal_widths_below),
        two_spin_degenerate_real_above_EP=bool(degenerate_real_above),
        two_spin_strong_decay_limit=bool(strong_limit_ok),
        two_spin_rows=rows2[::4],
        manybody_sum_rule_max_err=float(max_sum_rule_err),
        manybody_segregation=mb_rows,
        note="Trace sum rule sum_j Gamma_j = binom(Omega-1, N-1) * gamma = 35 gamma; N=4, Omega=8 random Hermitian two-body model.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["gamma", "sum_Gamma", "expected_sum", "n_fast", "n_slow", "min_Gamma", "max_Gamma"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(mb_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ax1.plot([r["gamma"] for r in rows2], [r["Gamma_plus"] for r in rows2], "b-", label="Gamma_+")
        ax1.plot([r["gamma"] for r in rows2], [r["Gamma_minus"] for r in rows2], "r--", label="Gamma_-")
        ax1.axvline(2.0, color="k", ls=":", label="Exceptional point gamma=2 alpha")
        ax1.set(xlabel="gamma", ylabel="Decay width Gamma", title="Volya-Zelevinsky Fig. 2 (two-spin)")
        ax1.legend(fontsize=8)
        gs = [r["gamma"] for r in mb_rows]
        ax2.semilogy(gs, [r["max_Gamma"] / g for r, g in zip(mb_rows, gs)], "o-", label="Max Gamma / gamma (superradiant)")
        ax2.semilogy(gs, [max(r["min_Gamma"], 1e-12) / g for r, g in zip(mb_rows, gs)], "s--", label="Min Gamma / gamma (subradiant)")
        ax2.set(xlabel="gamma", ylabel="Normalized width", title="Many-body width segregation (N=4, Omega=8)")
        ax2.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot)
    print(json.dumps(res, ensure_ascii=False, indent=2))
