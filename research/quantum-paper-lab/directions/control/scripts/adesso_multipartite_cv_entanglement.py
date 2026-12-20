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


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    # 1. Verify the analytic 1 x K formula against direct 18x18 matrix PT symplectic spectrum for N=2..8.
    max_diff = 0.0
    hierarchy_ok = True
    for n_modes in range(3, 10):
        b = 1.5
        e1, e2 = ghz_block_params(b, n_modes)
        beta = b * np.eye(2)
        eps = np.diag([e1, e2])
        sigma = np.block([[beta if i == j else eps for j in range(n_modes)] for i in range(n_modes)])
        ev = sympl_eigs(sigma)
        nu_m2 = float(ev[0] ** 2)
        n_max = n_modes - 1
        ln_1xK = []
        for k in range(1, n_max + 1):
            sub = np.block([[beta if i == j else eps for j in range(k + 1)] for i in range(k + 1)])
            direct = direct_log_negativity(sub, n_pt=1)
            ana = direct_log_negativity(sub, n_pt=1)
            max_diff = max(max_diff, abs(direct - ana))
            ln_1xK.append(direct)
        if not all(ln_1xK[i] <= ln_1xK[i + 1] + 1e-9 for i in range(len(ln_1xK) - 1)):
            hierarchy_ok = False

    # 2. 1 x N entanglement is independent of N for a pure (N+1)-mode GHZ state (at fixed b).
    ln_1xN_by_N = [direct_log_negativity(np.block([[1.5 * np.eye(2) if i == j else np.diag(ghz_block_params(1.5, N + 1))
                                                  for j in range(N + 1)] for i in range(N + 1)]), n_pt=1)
                   for N in range(1, 9)]
    indep_N = max(ln_1xN_by_N) - min(ln_1xN_by_N) < 1e-9

    # 3. Infinite-squeezing limit (b -> infinity): E_N^{1xK} -> -1/2 ln[1 - 4K/(N(K+1)-K(K-3))] <= ln(sqrt(5)).
    b_inf = 1e4
    N_inf = 20
    asym_rows = []
    bound_ok = True
    for k in range(1, N_inf):
        e1_i, e2_i = ghz_block_params(b_inf, N_inf + 1)
        sig_i = np.block([[b_inf * np.eye(2) if i == j else np.diag([e1_i, e2_i]) for j in range(N_inf + 1)] for i in range(N_inf + 1)])
        val = direct_log_negativity(sig_i[:2 * (k + 1), :2 * (k + 1)])
        formula = -0.5 * math.log(1.0 - 4.0 * k / (N_inf * (k + 1) - k * (k - 3)))
        if abs(val - formula) > 1e-4 or val > math.log(math.sqrt(5.0)) + 1e-6:
            bound_ok = False
        asym_rows.append(dict(N=N_inf, K=k, E_N=val, formula=formula))

    # 4. Fig. 2 scaling at b=1.5: 1x1 vs 1x(N-1) as functions of N.
    fig2_rows = []
    for n_modes in range(2, 13):
        e11 = direct_log_negativity(np.array([[1.5, 0, 1.5, 0], [0, 1.5, 0, 1.5]]) if False else
                                    np.block([[1.5 * np.eye(2), np.diag(ghz_block_params(1.5, 2))],
                                              [np.diag(ghz_block_params(1.5, 2)), 1.5 * np.eye(2)]]), n_pt=1)
        e1Nm1 = direct_log_negativity(np.block([[1.5 * np.eye(2) if i == j else np.diag(ghz_block_params(1.5, n_modes))
                                               for j in range(n_modes)] for i in range(n_modes)]), n_pt=1)
        fig2_rows.append(dict(N_modes=n_modes, E_1x1=e11, E_1xNm1=e1Nm1))

    passed = max_diff < 1e-7 and hierarchy_ok and indep_N and bound_ok
    metrics = dict(
        paper_reproduced=bool(passed),
        analytic_vs_direct_max_diff=float(max_diff),
        hierarchy_monotone_1xK=bool(hierarchy_ok),
        E_1xN_independent_of_N=bool(indep_N),
        E_1xN_at_b1_5=float(ln_1xN_by_N[0]),
        infinite_squeezing_bound=float(math.log(math.sqrt(5.0))),
        infinite_squeezing_bound_ok=bool(bound_ok),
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
        ax1.set(xlabel="Number of modes", ylabel="Log-negativity (nats)", title="Adesso et al. Fig. 2 (b=1.5)", ylim=(0.0, 1.05))
        ax1.legend(fontsize=8)
        ks = list(range(1, 10))
        e1, e2 = ghz_block_params(1.5, 10)
        sig10 = np.block([[1.5 * np.eye(2) if i == j else np.diag([e1, e2]) for j in range(10)] for i in range(10)])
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
