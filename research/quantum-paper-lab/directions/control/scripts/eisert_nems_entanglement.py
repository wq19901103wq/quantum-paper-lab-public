"""Eisert, Plenio, Bose & Hartley, PRL 93, 190402 (2004): entanglement in NEMS chains."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/eisert-nems-entanglement-20261220"


def chain_K(N, c, periodic=True, self_term=True):
    """Spring constant matrix K for H = 0.5 sum p_k^2 + 0.5 q^T K q (omega=1)."""
    K = np.eye(N) * (1.0 + 2.0 * c if self_term else 1.0)
    for k in range(N - 1):
        K[k, k + 1] = K[k + 1, k] = -c
    if periodic and N > 2:
        K[0, N - 1] = K[N - 1, 0] = -c
    elif periodic and N == 2:
        K[0, 1] = K[1, 0] = -2.0 * c
    return K


def evolve_cm(K, t, c, switching_time=0.0):
    """Exact second-moment evolution from the uncoupled ground state Gamma(0) = I.

    If switching_time > 0, c(s) = c * min(1, s / switching_time) is ramped linearly on [0, t]
    and integrated by Magnus/ midpoint substeps; otherwise the sudden switch is exact in normal modes.
    """
    N = K.shape[0]
    if switching_time <= 0.0 or t <= 0.0:
        w, V = np.linalg.eigh(K)
        om = np.sqrt(w)
        C = V @ np.diag(np.cos(om * t)) @ V.T
        S = V @ np.diag(np.sin(om * t) / om) @ V.T
        Cd = V @ np.diag(-om * np.sin(om * t)) @ V.T
        Sd = V @ np.diag(np.cos(om * t)) @ V.T
        return np.block([[C @ C.T + S @ S.T, C @ Cd.T + S @ Sd.T],
                         [Cd @ C.T + Sd @ S.T, Cd @ Cd.T + Sd @ Sd.T]])
    # Time-dependent quadratic Hamiltonian: propagator over M steps using exact 2x2 block at midpoint
    M = max(200, int(t * 200))
    dt = t / M
    U = np.eye(2 * N)
    base = np.eye(N) - K + np.diag(np.diag(K)) * 0.0  # unused placeholder
    for m in range(M):
        s = (m + 0.5) * dt
        frac = min(1.0, s / switching_time)
        # H = 0.5 p^2 + 0.5 q^T [(1-frac) I + frac K] q (assuming baseline K with c=0 is identity)
        K_mid = (1.0 - frac) * np.eye(N) + frac * K
        w, V = np.linalg.eigh(K_mid)
        om = np.sqrt(np.maximum(w, 1e-14))
        C = V @ np.diag(np.cos(om * dt)) @ V.T
        S = V @ np.diag(np.sin(om * dt) / om) @ V.T
        Cd = V @ np.diag(-om * np.sin(om * dt)) @ V.T
        Sd = V @ np.diag(np.cos(om * dt)) @ V.T
        U = np.block([[C, S], [Cd, Sd]]) @ U
    return U @ U.T


def log_negativity_pair(Gamma, i, j, N):
    """Logarithmic negativity E_N = max(0, -ln(nu_tilde_-)) in units where vacuum CM = I."""
    idx = [i, j, N + i, N + j]
    V = Gamma[np.ix_(idx, idx)]
    a, b, g = V[:2, :2], V[2:, 2:], V[:2, 2:]
    Delta = np.linalg.det(a) + np.linalg.det(b) - 2.0 * np.linalg.det(g)
    disc = max(0.0, Delta * Delta - 4.0 * np.linalg.det(V))
    nu = math.sqrt(max(0.0, 0.5 * (Delta - math.sqrt(disc))))
    return max(0.0, -math.log(nu)) if nu > 0 else 0.0


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    # Fig. 1: N=8 periodic (sites 0 and 4) and open (sites 0 and 7), c = 0.1, 0.2, 0.3.
    ts = np.linspace(0.0, 6.0, 241)
    summary = []
    for c in (0.1, 0.2, 0.3):
        K_per = chain_K(8, c, periodic=True)
        K_open = chain_K(8, c, periodic=False)
        per_vals = [log_negativity_pair(evolve_cm(K_per, t, c), 0, 4, 8) for t in ts]
        open_vals = [log_negativity_pair(evolve_cm(K_open, t, c), 0, 7, 8) for t in ts]
        for t, ep, eo in zip(ts, per_vals, open_vals):
            rows.append(dict(c=c, t=float(t), E_periodic=ep, E_open=eo))
        summary.append(dict(c=c, periodic_max=float(max(per_vals)), open_max=float(max(open_vals)),
                            periodic_first_peak_t=float(ts[int(np.argmax(per_vals))]),
                            open_first_peak_t=float(ts[int(np.argmax(open_vals))])))

    # Ground-state endpoint entanglement of the interacting N=8 chain (adiabatic limit reference).
    K_gs8 = chain_K(8, 0.1, periodic=False)
    w8, V8 = np.linalg.eigh(K_gs8)
    om8 = np.sqrt(w8)
    G_gs8 = np.block([[V8 @ np.diag(1.0 / om8) @ V8.T, np.zeros((8, 8))],
                      [np.zeros((8, 8)), V8 @ np.diag(om8) @ V8.T]])
    gs_endpoints = log_negativity_pair(G_gs8, 0, 7, 8)

    # Fig. 2: open chain N=8, c=0.1, maximum endpoint entanglement vs switching time t'.
    switch_rows = []
    for tp in (0.0, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 24.0):
        t_end = max(4.0, 2.0 * tp + 2.0)
        grid = np.linspace(0.0, t_end, 80)
        mx = max(log_negativity_pair(evolve_cm(chain_K(8, 0.1, periodic=False), t, 0.1, switching_time=tp), 0, 7, 8)
                 for t in grid)
        switch_rows.append(dict(switching_time=tp, max_E_N=mx))

    # Two-oscillator system at c=0.4: direct dipole coupling -2 c q1 q2 (no self-term) and spring model.
    K2_direct = chain_K(2, 0.4, periodic=True, self_term=False)
    mx_direct = max(log_negativity_pair(evolve_cm(K2_direct, t, 0.4), 0, 1, 2) for t in np.linspace(0, 10, 1001))
    K2_spring = chain_K(2, 0.4, periodic=False, self_term=True)
    mx_spring = max(log_negativity_pair(evolve_cm(K2_spring, t, 0.4), 0, 1, 2) for t in np.linspace(0, 10, 1001))

    passed = (gs_endpoints > 0.0
              and all(s["periodic_max"] > 0.1 and s["open_max"] > 0.05 for s in summary)
              and switch_rows[0]["max_E_N"] > 0.9 * summary[0]["open_max"]
              and switch_rows[2]["max_E_N"] > 0.95 * switch_rows[0]["max_E_N"]
              and switch_rows[-1]["max_E_N"] < switch_rows[0]["max_E_N"]
              and mx_direct > 0.6)
    metrics = dict(
        paper_reproduced=bool(passed),
        fig1_summary=summary,
        interacting_ground_state_endpoints_N8_c0_1=gs_endpoints,
        fig2_switching=switch_rows,
        two_oscillators_c0_4=dict(max_E_N_direct_coupling=mx_direct, max_E_N_spring_model=mx_spring, paper_claim="> 0.6"),
        note="Sudden-switch normal-mode propagator exact; linear switching integrated with midpoint exact substeps (200 steps/unit time).",
    )
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["c", "t", "E_periodic", "E_open"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.0))
        for c, col in ((0.1, "0.25"), (0.2, "0.5"), (0.3, "0.75")):
            sub = [r for r in rows if r["c"] == c]
            ax1.plot([r["t"] for r in sub], [r["E_periodic"] for r in sub], color=col, lw=1.2, label=f"Periodic c={c}")
            ax1.plot([r["t"] for r in sub], [r["E_open"] for r in sub], color=col, ls="--", lw=1.1)
        ax1.set(xlabel="t", ylabel="Logarithmic negativity E_N", title="Eisert et al. Fig. 1: N=8 chains")
        ax1.legend(fontsize=8)
        ax2.plot([r["switching_time"] for r in switch_rows], [r["max_E_N"] for r in switch_rows], "bo-", lw=1.3)
        ax2.axvline(1.0, color="gray", ls=":", lw=0.9)
        ax2.set(xlabel="Switching time t'", ylabel="Max endpoint E_N", title="Fig. 2: open chain N=8, c=0.1")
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
