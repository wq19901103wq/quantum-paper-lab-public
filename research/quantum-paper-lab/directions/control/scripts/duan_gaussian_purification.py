"""Duan, Giedke, Cirac & Zoller, PRL 84, 4002 (2000): purification of Gaussian CV entanglement."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/duan-gaussian-purification-20261220"


def tmsv_entropy(r):
    """Von Neumann entropy (ebits) of a two-mode squeezed vacuum with squeezing r."""
    c2, s2 = math.cosh(r) ** 2, math.sinh(r) ** 2
    return c2 * math.log2(c2) - s2 * math.log2(s2) if s2 else 0.0


def f_j(j, m):
    """Number of ways to distribute total excitation j among m pairs: binom(j+m-1, j)."""
    return math.comb(j + m - 1, j)


def outcome_dist(lam, m, loss_exp=0.0, j_max=400):
    """p_j = (1-lam^2)^m lam^{2j} f_j^{(m)} exp(-loss_exp * j)."""
    j = np.arange(j_max)
    fj = np.array([f_j(int(v), m) for v in j], dtype=float)
    pj = (1.0 - lam * lam) ** m * (lam * lam) ** j * fj * np.exp(-loss_exp * j)
    ent = np.log2(np.maximum(fj, 1.0))
    return j, fj, pj, ent


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    r = 1.0
    lam = math.tanh(r)
    e_init = tmsv_entropy(r)
    dist_rows = []
    for m in (1, 2, 4, 8, 16):
        j, fj, pj, ent = outcome_dist(lam, m)
        norm = float(np.sum(pj))
        mean_e = float(np.sum(pj * ent))
        prob_improve = float(np.sum(pj[ent > e_init]))
        eff_yield = mean_e / m
        # Chain rule for the joint photon-number entropy: H(J) + E_out = m E_in.
        positive = pj[pj > 0]
        h_j = -float(positive @ np.log2(positive))
        dist_rows.append(dict(m=m, prob_sum=norm, mean_E_out=mean_e,
                              entropy_balance_error=abs(h_j + mean_e - m * e_init), E_per_pair_initial=e_init,
                              E_per_pair_distilled=eff_yield, prob_ent_increase=prob_improve))

    # Lossy channel: double coincidence j_A = j_B = j suppresses single-jump states.
    # For eta_A = eta_B = 0.02, tau = 1: loss_exp = (eta_A + eta_B)*tau = 0.04.
    loss_rows = []
    for m in (2, 8):
        j, fj, pj0, ent = outcome_dist(lam, m, loss_exp=0.0)
        _, _, pj1, ent_loss = outcome_dist(lam, m, loss_exp=0.04)
        # Conditional on j_A = j_B, distribution renormalizes pj1 / sum(pj1)
        cond_p = pj1 / np.sum(pj1)
        # Independently sum a single pair's survival series and take its m-th power.
        expected = ((1 - lam**2) / (1 - lam**2 * math.exp(-0.04)))**m
        loss_rows.append(dict(m=m, survival_error=abs(float(pj1.sum()) - expected),
                              fixed_j_entropy_error=float(np.max(np.abs(ent_loss - ent))), total_yield_no_loss=float(np.sum(pj0)), total_yield_with_loss=float(np.sum(pj1)),
                              mean_E_cond_no_loss=float(np.sum(pj0 * ent)),
                              mean_E_cond_loss=float(np.sum(cond_p * ent))))

    # Cavity-enhanced cross-Kerr QND measurement window (Eq. 9).
    chi = 2.0 * math.pi * 0.1e6
    kappa = 2.0 * math.pi * 4.0e6
    gamma = 2.0 * math.pi * 100.0e6
    g = 100.0
    n_bar = math.sinh(1.0) ** 2
    T_min = gamma / (64.0 * g * g * chi * chi)
    T_max = 1.0 / (kappa * n_bar)
    T_example = 8.0e-9

    passed = (all(abs(d["prob_sum"] - 1.0) < 1e-9 for d in dist_rows)
              and all(dist_rows[i]["E_per_pair_distilled"] < dist_rows[i + 1]["E_per_pair_distilled"] for i in range(len(dist_rows) - 1))
              and all(d["entropy_balance_error"] < 1e-9 for d in dist_rows)
              and all(d["survival_error"] < 1e-9 and d["fixed_j_entropy_error"] < 1e-12 for d in loss_rows)
              and all(d["prob_ent_increase"] > 0.5 for d in dist_rows if d["m"] >= 4)
              and all(0.0 < d["total_yield_with_loss"] < d["total_yield_no_loss"] for d in loss_rows)
              and T_min < T_example < T_max)
    metrics = dict(
        paper_reproduced=bool(passed),
        initial_TMSV_r1_entropy_ebits=e_init,
        pure_state_distillation=dist_rows,
        lossy_double_coincidence=loss_rows,
        qnd_measurement_window=dict(n_bar=n_bar, T_min_ns=T_min * 1e9, T_max_ns=T_max * 1e9,
                                    T_example_ns=8.0, ratio_to_min=T_example / T_min, ratio_to_max=T_example / T_max),
        note="Logarithms base 2 (ebits); total yield with loss is reduced by exp[-(eta_A+eta_B) tau j], while conditional entanglement at fixed j is unchanged.",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        cols = ["m", "prob_sum", "mean_E_out", "E_per_pair_initial", "E_per_pair_distilled", "prob_ent_increase"]
        wr = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        wr.writeheader()
        for d in dist_rows:
            wr.writerow({k: d[k] for k in cols})
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        j, fj, pj, ent = outcome_dist(lam, 4)
        ax1.bar(j[:25], ent[:25], color="#1f77b4", alpha=0.7, label="E(|j>) = log2 f_j^(4)")
        ax1.axhline(e_init, color="red", ls="--", label=f"Initial E = {e_init:.3f}")
        ax1.set(xlabel="Total excitation j", ylabel="Entanglement (ebits)", title="Duan et al.: QND outcome entanglement (m=4)")
        ax1.legend(fontsize=8)
        ms = [d["m"] for d in dist_rows]
        ax2.plot(ms, [d["E_per_pair_distilled"] / e_init for d in dist_rows], "bo-", lw=1.3, label="Efficiency E_out/(m E_init)")
        ax2.plot(ms, [d["prob_ent_increase"] for d in dist_rows], "r^-", lw=1.2, label="Prob(E_out > E_init)")
        ax2.set(xlabel="Number of pairs m", ylabel="Ratio / Probability", title="Asymptotic optimality")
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
