"""Opatrny, Kurizki & Welsch, PRA 61, 032302 (2000): CV teleportation by photon subtraction."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import eval_genlaguerre, gammaln

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/opatrny-photon-subtraction-20261220"


def resource_coeffs(q, n1=0, n2=0, r1=0.0, r2=0.0, k_max=36):
    """Eq. (34): normalized diagonal Fock amplitudes c_k of the conditionally entangled state."""
    t2 = 1.0 - r1 * r1
    ks = np.arange(max(0, n2 - n1), k_max)
    log_r_term = (n1 + n2) * math.log(r1) if r1 > 0 else 0.0
    log_c = (0.5 * math.log1p(-q * q) + gammaln(ks + n1 + 1) - 0.5 * gammaln(ks + 1)
             - 0.5 * gammaln(ks + n1 - n2 + 1) - 0.5 * math.lgamma(n1 + 1) - 0.5 * math.lgamma(n2 + 1)
             + log_r_term + ks * math.log(t2) + (ks + n1) * math.log(q))
    c = np.exp(log_c)
    prob = float(np.sum(c * c))
    return ks, c / math.sqrt(prob), prob


def entropy_bits(c):
    p = c * c
    p = p[p > 1e-16]
    return float(-np.sum(p * np.log2(p)))


def cat_amplitudes(alpha, n_max=32):
    """Normalized odd cat (|alpha> - |-alpha>) Fock amplitudes a_n."""
    ns = np.arange(n_max + 1)
    fac = np.array([math.factorial(int(v)) for v in ns], dtype=float)
    norm2 = 2.0 - 2.0 * math.exp(-2.0 * abs(alpha) ** 2)
    amp = np.where(ns % 2 == 1, math.sqrt(4.0 / norm2) * math.exp(-0.5 * abs(alpha) ** 2) * alpha ** ns / np.sqrt(fac), 0.0)
    return amp


def displacement_matrix(beta, n_max=32):
    """Fock matrix elements D_{m,n}(beta) = <m|exp(beta a^dag - beta* a)|n> in [x,p]=i units."""
    y = abs(beta) ** 2
    env = math.exp(-0.5 * y)
    D = np.zeros((n_max + 1, n_max + 1), dtype=complex)
    for m in range(n_max + 1):
        for n in range(m + 1):
            D[m, n] = math.sqrt(math.factorial(n) / math.factorial(m)) * beta ** (m - n) * env * eval_genlaguerre(n, m - n, y)
            if m != n:
                D[n, m] = ((-1) ** (m - n)) * D[m, n].conjugate()
    return D


def teleportation_out(alpha, q, n_sub=0, r_bs=0.0, n_max=32, n_grid=101, beta_max=8.5):
    """Exact Hofmann transfer operator T(beta) = 1/sqrt(pi) sum_n c_n D(beta)|n><n|D(-beta)."""
    _, c, prob_cm = resource_coeffs(q, n_sub, n_sub, r_bs, r_bs, k_max=n_max + 1)
    a_in = cat_amplitudes(alpha, n_max)
    betas = np.linspace(-beta_max, beta_max, n_grid)
    db = (2.0 * beta_max / (n_grid - 1)) ** 2
    rho_out = np.zeros((n_max + 1, n_max + 1), dtype=complex)
    for bx in betas:
        for by in betas:
            beta = bx + 1j * by
            t_vec = displacement_matrix(beta, n_max) @ (c * (displacement_matrix(-beta, n_max) @ a_in))
            b_vec = t_vec / math.sqrt(math.pi)
            rho_out += db * np.outer(b_vec, b_vec.conj())
    f_avg = float(np.real(np.vdot(a_in, rho_out @ a_in)))
    return f_avg, rho_out, prob_cm


def marginal_x(rho, x_grid):
    """Position probability density |<x|psi>|^2 in [x,p]=i units (vacuum pi^{-1/2} e^{-x^2})."""
    xs = np.asarray(x_grid)
    n_max = rho.shape[0] - 1
    H = np.stack([np.polynomial.hermite.Hermite.basis(n)(xs) for n in range(n_max + 1)], axis=0)
    pref = np.array([1.0 / math.sqrt(2.0 ** n * math.factorial(n) * math.sqrt(math.pi)) for n in range(n_max + 1)])
    phi = pref[:, None] * H * np.exp(-0.5 * xs * xs)[None, :]
    return np.real(np.einsum("ix,ij,jx->x", phi, rho, phi))


def fringe_visibility(xs, px):
    """Central interference fringe visibility (P_peak - P(0)) / (P_peak + P(0))."""
    p_center = float(px[np.argmin(np.abs(xs))])
    p_peak = float(np.max(px[np.abs(xs) < 1.5]))
    return (p_peak - p_center) / (p_peak + p_center)


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    q = 0.8178
    alpha = 1.5j
    ent_rows = []
    for n_sub in range(5):
        r_list = np.linspace(0.0, 0.6, 25) if n_sub > 0 else np.array([0.0])
        for r_bs in r_list:
            _, c, prob = resource_coeffs(q, n_sub, n_sub, r_bs, r_bs, k_max=40)
            ent_rows.append(dict(n=n_sub, r=r_bs, entropy_bits=entropy_bits(c), cm_prob=prob))
    e_orig = ent_rows[0]["entropy_bits"]
    max_gain_n1 = max(r["entropy_bits"] for r in ent_rows if r["n"] == 1) - e_orig

    f_twb, rho_twb, p_twb = teleportation_out(alpha, q, 0, 0.0)
    f_ps, rho_ps, p_ps = teleportation_out(alpha, q, 1, 0.15)

    xs = np.linspace(-4.5, 4.5, 451)
    in_rho = np.outer(cat_amplitudes(alpha), cat_amplitudes(alpha).conj())
    px_in = marginal_x(in_rho, xs)
    px_twb = marginal_x(rho_twb, xs)
    px_ps = marginal_x(rho_ps, xs)
    vis_twb = fringe_visibility(xs, px_twb)
    vis_ps = fringe_visibility(xs, px_ps)

    passed = (abs(f_twb - 0.6463) <= 5e-5 and abs(f_ps - 0.7444) <= 5e-5
              and abs(vis_twb - 0.266) <= 0.0005 and abs(vis_ps - 0.482) <= 0.0005
              and abs(p_ps - 0.0039) < 2e-4 and max_gain_n1 > 1.0)
    metrics = dict(
        paper_reproduced=bool(passed),
        q=q,
        main_example=dict(alpha="1.5i", n_sub=1, r_bs=0.15,
                          F_twb=f_twb, paper_F_twb=0.6463, F_ps=f_ps, paper_F_ps=0.7444,
                          cm_prob_ps=p_ps, paper_cm_prob=0.0039,
                          fringe_visibility_twb=vis_twb, paper_vis_twb=0.266,
                          fringe_visibility_ps=vis_ps, paper_vis_ps=0.482),
        fig2_max_entanglement_gain_n1_bits=float(max_gain_n1),
        note="Fock-space Hofmann transfer operator with Opatrny's finite-reflectance coefficients Eq. (34) (n_max=32, beta grid 101x101 on [-8.5,8.5]^2); quadrature convention [x,p]=i.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["n", "r", "entropy_bits", "cm_prob"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(ent_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        for n_sub, col in ((0, "k"), (1, "#1f77b4"), (2, "#2ca02c"), (3, "#d62728")):
            sub = [r for r in ent_rows if r["n"] == n_sub]
            ax1.plot([r["r"] for r in sub], [r["entropy_bits"] for r in sub], color=col, lw=1.3, label=f"n={n_sub}")
        ax1.set(xlabel="Beam-splitter field reflectance r", ylabel="Entanglement (ebits)", title="Opatrny et al. Fig. 2")
        ax1.legend(fontsize=8)
        ax2.plot(xs, px_in, "k:", lw=1.3, label="Input odd cat")
        ax2.plot(xs, px_twb, "--", color="#ff7f0e", lw=1.3, label=f"TWB (F={f_twb:.4f}, V={vis_twb:.3f})")
        ax2.plot(xs, px_ps, "-", color="#1f77b4", lw=1.3, label=f"PS r=0.15 (F={f_ps:.4f}, V={vis_ps:.3f})")
        ax2.set(xlabel="x quadrature", ylabel="Probability density", title="Fig. 7: teleported odd cat fringes")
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
