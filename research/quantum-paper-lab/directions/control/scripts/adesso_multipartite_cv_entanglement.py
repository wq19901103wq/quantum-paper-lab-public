"""Adesso, Serafini & Illuminati, PRL 93, 220504 (2004): multipartite CV entanglement scaling."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/adesso-multipartite-cv-entanglement-20261220"


def ghz_block_params(b, n_modes):
    """Pure fully symmetric (N+1)-mode GHZ CM parameters: beta = diag(b,b), eps = diag(e1,e2)."""
    N = n_modes - 1
    root = math.sqrt((b * b - 1.0) * (b * b * (N + 1) ** 2 - (N - 1) ** 2))
    e1 = (1.0 + b * b * (N - 1) - N + root) / (2.0 * b * N)
    e2 = (1.0 + b * b * (N - 1) - N - root) / (2.0 * b * N)
    return e1, e2


def sympl_eigs(cm):
    """Symplectic eigenvalues of a 2n x 2n CM in vacuum=1 units."""
    n = cm.shape[0] // 2
    J = np.array([[0.0, 1.0], [-1.0, 0.0]])
    omega = np.kron(np.eye(n), J)
    ev = np.sort(np.abs(np.linalg.eigvals(1j * omega @ cm)))
    return ev[::2]


def direct_log_negativity(cm, n_pt=1):
    """Exact log-negativity (natural log) from the PT symplectic spectrum."""
    lam = np.eye(cm.shape[0])
    for k in range(n_pt):
        lam[2 * k + 1, 2 * k + 1] = -1.0
    pt = lam @ cm @ lam
    ev = sympl_eigs(pt)
    return float(-np.sum(np.log(ev[ev < 1.0 - 1e-10])))


def ghz_covariance(b, n_modes):
    beta = b * np.eye(2)
    eps = np.diag(ghz_block_params(b, n_modes))
    return np.block([[beta if i == j else eps for j in range(n_modes)] for i in range(n_modes)])


def localized_log_negativity(b, e1, e2, k):
    """Two-mode PT invariants for the first mode and the collective mode of the other K."""
    x, p = b + (k - 1) * e1, b + (k - 1) * e2
    delta_pt = b * b + x * p - 2 * k * e1 * e2
    determinant = (b * x - k * e1**2) * (b * p - k * e2**2)
    nu_sq = 2 * determinant / (delta_pt + math.sqrt(max(0.0, delta_pt**2 - 4 * determinant)))
    return max(0.0, -0.5 * math.log(nu_sq))


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    b = 1.5
    max_diff = 0.0
    hierarchy_ok = True
    for n_modes in range(3, 10):
        sigma = ghz_covariance(b, n_modes)
        e1, e2 = ghz_block_params(b, n_modes)
        ln_1xK = []
        for k in range(1, n_modes):
            stop = 2 * (k + 1)
            direct = direct_log_negativity(sigma[:stop, :stop])
            ana = localized_log_negativity(b, e1, e2, k)
            max_diff = max(max_diff, abs(direct - ana))
            ln_1xK.append(direct)
        hierarchy_ok &= all(left <= right + 1e-9 for left, right in zip(ln_1xK, ln_1xK[1:]))

    # A pure 1 x N split has log-negativity acosh(b) from the single-mode marginal.
    ln_1xN_by_N = [direct_log_negativity(ghz_covariance(b, n)) for n in range(2, 13)]
    full_diff = max(abs(value - math.acosh(b)) for value in ln_1xN_by_N)
    indep_N = max(ln_1xN_by_N) - min(ln_1xN_by_N) < 1e-9 and full_diff < 1e-9

    # 3. Infinite-squeezing limit (b -> infinity): E_N^{1xK} -> -1/2 ln[1 - 4K/(N(K+1)-K(K-3))] <= ln(sqrt(5)).
    b_inf = 1e4
    N_inf = 20
    asym_rows = []
    bound_ok = True
    sig_i = ghz_covariance(b_inf, N_inf + 1)
    for k in range(1, N_inf):
        val = direct_log_negativity(sig_i[:2 * (k + 1), :2 * (k + 1)])
        formula = -0.5 * math.log(1.0 - 4.0 * k / (N_inf * (k + 1) - k * (k - 3)))
        if abs(val - formula) > 1e-4 or val > math.log(math.sqrt(5.0)) + 1e-6:
            bound_ok = False
        asym_rows.append(dict(N=N_inf, K=k, E_N=val, formula=formula))

    # Fig. 2 uses N+1 total modes. The 1 x (N-1) partition discards one mode.
    fig2_rows = []
    for n_modes in range(3, 13):
        sigma = ghz_covariance(b, n_modes)
        fig2_rows.append(dict(N_modes=n_modes,
                              E_1x1=direct_log_negativity(sigma[:4, :4]),
                              E_1xNm1=direct_log_negativity(sigma[:-2, :-2])))
    fig2_trends_ok = all(
        left["E_1x1"] > right["E_1x1"] and left["E_1xNm1"] < right["E_1xNm1"]
        for left, right in zip(fig2_rows, fig2_rows[1:])
    )
    metrics = dict(
        paper_reproduced=False,
        unchecked_paper_targets=["Fig. 1", "Fig. 2 quantitative comparison with the published curves"],
        analytic_vs_direct_ok=max_diff < 1e-9,
        analytic_vs_direct_max_diff=float(max_diff),
        hierarchy_monotone_1xK=bool(hierarchy_ok),
        E_1xN_independent_of_N=bool(indep_N),
        E_1xN_at_b1_5=float(ln_1xN_by_N[0]),
        infinite_squeezing_bound=float(math.log(math.sqrt(5.0))),
        infinite_squeezing_bound_ok=bool(bound_ok),
        full_partition_max_diff=full_diff,
        infinite_squeezing_samples=asym_rows,
        fig2_trends_ok=fig2_trends_ok,
        fig2_scaling=fig2_rows,
        note="Natural logarithms (nats), vacuum CM = 1; verified for pure (N+1)-mode GHZ-type states of Eq. (1).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["N_modes", "E_1x1", "E_1xNm1"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(fig2_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ns = [r["N_modes"] for r in fig2_rows]
        ax1.plot(ns, [r["E_1x1"] for r in fig2_rows], "o-", lw=1.3, label="1 x 1")
        ax1.plot(ns, [r["E_1xNm1"] for r in fig2_rows], "s-", lw=1.3, label="1 x (N-1)")
        ax1.axhline(ln_1xN_by_N[0], color="gray", ls="--", label="1 x N (const)")
        ax1.set(xlabel="Number of modes", ylabel="Log-negativity (nats)", title="Fig. 2 model sweep (b=1.5)", ylim=(0.0, 1.05))
        ax1.legend(fontsize=8)
        ks = list(range(1, 10))
        sig10 = ghz_covariance(b, 10)
        hier = [direct_log_negativity(sig10[:2 * (k + 1), :2 * (k + 1)], n_pt=1) for k in ks]
        ax2.plot(ks, hier, "bs-", lw=1.3, label="b=1.5, N=9")
        ks_inf = [r["K"] for r in asym_rows[:9]]
        ax2.plot(ks_inf, [r["E_N"] for r in asym_rows[:9]], "r^--", lw=1.3, label="b -> inf, N=20")
        ax2.set(xlabel="K in 1 x K partition", ylabel="Log-negativity (nats)", title="Multipartite entanglement hierarchy")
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
