"""Browne, Eisert, Scheel & Plenio, PRA 67, 062320 (2003): driving non-Gaussian to Gaussian states."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
from scipy.special import gammaln

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/browne-gaussification-20261220"


def step_schmidt(alpha, n_max=40):
    """Eq. (6): alpha_n' = 2^{-n} sum_{r=0}^n binom(n,r) alpha_r alpha_{n-r}."""
    a = np.zeros(n_max + 1)
    n_vals = np.arange(n_max + 1)
    for n in range(n_max + 1):
        r = np.arange(n + 1)
        log_binom = gammaln(n + 1) - gammaln(r + 1) - gammaln(n - r + 1)
        a[n] = (2.0 ** (-n)) * np.sum(np.exp(log_binom) * alpha[r] * alpha[n - r])
    return a


def fidelity_with_tmsv(alpha, lam):
    """Overlap squared of the normalized Schmidt state with TMSV of parameter lam."""
    norm2 = float(np.sum(alpha * alpha))
    tmsv_norm2 = 1.0 / (1.0 - lam * lam)
    overlap = float(np.sum(alpha * lam ** np.arange(len(alpha)))) / math.sqrt(norm2 * tmsv_norm2)
    return overlap * overlap


def step_general(A):
    """Eq. (23): 2D recurrence on a truncated (M x N) Fock grid."""
    M, N = A.shape
    out = np.zeros_like(A)
    binom = [[math.comb(m, r) for r in range(m + 1)] for m in range(M)]
    for m in range(M):
        for n in range(N):
            rs = np.arange(m + 1)[:, None]
            ss = np.arange(n + 1)[None, :]
            sub = A[: m + 1, : n + 1] * A[m::-1, n::-1]
            signs = (-1.0) ** ((m + n) - (rs + ss))
            weights = np.sqrt(np.array(binom[m])[:, None] * np.array(binom[n])[None, :])
            out[m, n] = (2.0 ** (-0.5 * (m + n))) * float(np.sum(sub * signs * weights))
    return out


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Initial state |0,0> + lambda |1,1>: ratio invariance (Eq. 12), convergence to lambda^n, Figs. 2-3.
    rows = []
    curves = {}
    for lam in (0.2, 0.5, 0.8):
        alpha = np.zeros(41)
        alpha[0], alpha[1] = 1.0, lam
        norm2 = 1.0 + lam * lam
        succ_prod = 1.0
        ratio_max_dev = 0.0
        for i in range(1, 6):
            alpha = step_schmidt(alpha)
            succ_prod *= float(np.sum(alpha * alpha)) / (norm2 * norm2)
            norm2 = float(np.sum(alpha * alpha))
            ratio_max_dev = max(ratio_max_dev, abs(alpha[1] / alpha[0] - lam))
            if i <= 3:
                rows.append(dict(lam=lam, iteration=i, success_prob=succ_prod,
                                 fidelity=fidelity_with_tmsv(alpha, lam),
                                 alpha1_over_alpha0=alpha[1] / alpha[0]))
        # Convergence after 16 iterations
        for _ in range(11):
            alpha = step_schmidt(alpha)
        err_inf = float(np.max(np.abs(alpha[:15] / alpha[0] - lam ** np.arange(15))))
        curves[str(lam)] = err_inf

    lam05_p3 = [r["success_prob"] for r in rows if r["lam"] == 0.5 and r["iteration"] == 3][0]
    lam05_f3 = [r["fidelity"] for r in rows if r["lam"] == 0.5 and r["iteration"] == 3][0]
    ratio_ok = all(r["alpha1_over_alpha0"] == r["lam"] or abs(r["alpha1_over_alpha0"] - r["lam"]) < 1e-14 for r in rows)

    # 2. General 2D state with alpha_10 = 0.3, alpha_01 = -0.2, alpha_11 = 0.4 (Eqs. 23, 40).
    A = np.zeros((7, 7))
    A[0, 0], A[1, 0], A[0, 1], A[1, 1] = 1.0, 0.3, -0.2, 0.4
    A1 = step_general(A)
    odd_vanish = max(abs(A1[1, 0]), abs(A1[0, 1]), abs(A1[1, 2]), abs(A1[2, 1]))
    gamma_11 = A1[1, 1] - A1[0, 1] * A1[1, 0]
    gamma_20 = math.sqrt(2.0) * A1[2, 0] - A1[1, 0] ** 2
    gamma_02 = math.sqrt(2.0) * A1[0, 2] - A1[0, 1] ** 2
    for _ in range(14):
        A1 = step_general(A1)
    A1 /= A1[0, 0]
    gamma_matrix = np.array([[gamma_20, gamma_11], [gamma_11, gamma_02]])
    spec_norm = float(np.linalg.norm(gamma_matrix, 2))
    # Compare iterated coefficients against Q(Gamma)|0,0> (Eqs. 29-30)
    from math import factorial
    q_diff = 0.0
    for m in range(4):
        for n in range(4):
            if (m + n) % 2 == 1:
                continue
            val = 0.0
            if m % 2 == 0 and n % 2 == 0:
                mm, nn = m // 2, n // 2
                for s in range(min(mm, nn) + 1):
                    val += (gamma_12 := gamma_11) ** (2 * s) / factorial(2 * s) * (gamma_20 / 2) ** (mm - s) / factorial(mm - s) * (gamma_02 / 2) ** (nn - s) / factorial(nn - s)
                val *= math.sqrt(factorial(2 * mm) * factorial(2 * nn))
            else:
                mm, nn = (m - 1) // 2, (n - 1) // 2
                for s in range(min(mm, nn) + 1):
                    val += gamma_11 ** (2 * s + 1) / factorial(2 * s + 1) * (gamma_20 / 2) ** (mm - s) / factorial(mm - s) * (gamma_02 / 2) ** (nn - s) / factorial(nn - s)
                val *= math.sqrt(factorial(2 * mm + 1) * factorial(2 * nn + 1))
            q_diff = max(q_diff, abs(A1[m, n] - val))

    passed = (ratio_ok and lam05_p3 > 0.5 and lam05_f3 > 0.99
              and all(v < 1e-4 for v in curves.values()) and odd_vanish < 1e-14 and q_diff < 5e-5)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        schmidt_iterations=rows,
        convergence_err_after_8_steps=curves,
        lambda0_5_step3_success_prob=lam05_p3,
        lambda0_5_step3_fidelity=lam05_f3,
        general_2d_odd_after_1_step=odd_vanish,
        general_2d_Gamma_spectral_norm=spec_norm,
        general_2d_vs_Q_Gamma_max_diff=q_diff,
        note="Unnormalized Schmidt coefficients alpha_00^(0)=1; success probability is the product of conditional vacuum-projection probabilities over iterations.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["lam", "iteration", "success_prob", "fidelity", "alpha1_over_alpha0"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        for lam, col in ((0.2, "#1f77b4"), (0.5, "#2ca02c"), (0.8, "#d62728")):
            sub = [r for r in rows if r["lam"] == lam]
            ax1.plot([r["iteration"] for r in sub], [r["success_prob"] for r in sub], "o-", color=col, label=f"p_succ lambda={lam}")
            ax2.plot([r["iteration"] for r in sub], [r["fidelity"] for r in sub], "s--", color=col, label=f"F lambda={lam}")
        ax1.axhline(0.5, color="gray", ls=":", label="0.5")
        ax1.set(xlabel="Iteration i", ylabel="Total success probability", title="Browne et al. Fig. 2")
        ax1.legend(fontsize=8)
        ax2.set(xlabel="Iteration i", ylabel="Fidelity with TMSV", title="Fig. 3: fidelity vs iteration")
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
