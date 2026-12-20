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


def _mode_step(omega, dt):
    cosine = np.cos(omega * dt)
    sine = np.sin(omega * dt)
    return np.stack((cosine, sine / omega, -omega * sine, cosine), axis=-1).reshape(-1, 2, 2)


def _covariance_samples(K, times, switching_time=0.0):
    """Yield covariances at ascending times, ordered as all q then all p."""
    w, modes = np.linalg.eigh(K)
    omega = np.sqrt(w)
    ramp_time = 0.0
    ramp = np.broadcast_to(np.eye(2), (len(w), 2, 2))
    for t in times:
        target = min(max(0.0, t), switching_time)
        if target > ramp_time:
            steps = math.ceil((target - ramp_time) * 200)
            dt = (target - ramp_time) / steps
            for step in range(steps):
                fraction = (ramp_time + (step + 0.5) * dt) / switching_time
                ramp = _mode_step(np.sqrt(1.0 + fraction * (w - 1.0)), dt) @ ramp
            ramp_time = target
        propagator = _mode_step(omega, t - ramp_time) @ ramp
        cm = propagator @ propagator.transpose(0, 2, 1)
        qq = (modes * cm[:, 0, 0]) @ modes.T
        qp = (modes * cm[:, 0, 1]) @ modes.T
        pp = (modes * cm[:, 1, 1]) @ modes.T
        yield np.block([[qq, qp], [qp.T, pp]])


def evolve_cm(K, t, c, switching_time=0.0):
    """Evolve the uncoupled vacuum, optionally ramping linearly to the final K."""
    return next(_covariance_samples(K, [t], switching_time))


def log_negativity_pair(Gamma, i, j, N):
    """Logarithmic negativity E_N = max(0, -ln(nu_tilde_-)) in units where vacuum CM = I."""
    idx = [i, N + i, j, N + j]
    V = Gamma[np.ix_(idx, idx)]
    # Partial transpose flips p_j. Cholesky gives a Hermitian matrix
    # with the same spectrum as i Omega V_PT.
    omega_pt = np.array([[0, 1, 0, 0], [-1, 0, 0, 0],
                         [0, 0, 0, -1], [0, 0, 1, 0]])
    L = np.linalg.cholesky(V)
    nu = np.min(np.abs(np.linalg.eigvalsh(1j * (L.T @ omega_pt @ L))))
    return max(0.0, -math.log(nu))


def _first_peak_time(times, values):
    for k in range(1, len(values) - 1):
        if values[k] > 1e-12 and values[k - 1] < values[k] >= values[k + 1]:
            return float(times[k])
    return None


def run(output, plot=False):
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    # Fig. 1: N=8 periodic (sites 0 and 4) and open (sites 0 and 7), c = 0.1, 0.2, 0.3.
    ts = np.linspace(0.0, 50.0, 2001)
    periodic_times = ts[ts <= 40.0]
    summary = []
    for c in (0.1, 0.2, 0.3):
        K_per = chain_K(8, c, periodic=True)
        K_open = chain_K(8, c, periodic=False)
        per_vals = [log_negativity_pair(cm, 0, 4, 8) for cm in _covariance_samples(K_per, ts)]
        open_vals = [log_negativity_pair(cm, 0, 7, 8) for cm in _covariance_samples(K_open, ts)]
        for t, ep, eo in zip(ts, per_vals, open_vals):
            rows.append(dict(c=c, t=float(t), E_periodic=ep, E_open=eo))
        periodic_vals = per_vals[:len(periodic_times)]
        summary.append(dict(c=c, periodic_max=float(max(periodic_vals)), open_max=float(max(open_vals)),
                            periodic_first_peak_t=_first_peak_time(periodic_times, periodic_vals),
                            open_first_peak_t=_first_peak_time(ts, open_vals),
                            open_max_t_le_6=float(max(v for t, v in zip(ts, open_vals) if t <= 6.0))))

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
        # Use the same observation duration after the end of each ramp.
        grid = np.concatenate((ts[ts < tp], tp + ts))
        mx = max(log_negativity_pair(cm, 0, 7, 8) for cm in _covariance_samples(K_gs8, grid, tp))
        switch_rows.append(dict(switching_time=tp, max_E_N=mx, time_end=float(grid[-1])))

    # Two-oscillator system at c=0.4: direct dipole coupling -2 c q1 q2 (no self-term) and spring model.
    K2_direct = chain_K(2, 0.4, periodic=True, self_term=False)
    mx_direct = max(log_negativity_pair(evolve_cm(K2_direct, t, 0.4), 0, 1, 2) for t in np.linspace(0, 10, 1001))
    K2_spring = chain_K(2, 0.4, periodic=False, self_term=True)
    mx_spring = max(log_negativity_pair(evolve_cm(K2_spring, t, 0.4), 0, 1, 2) for t in np.linspace(0, 10, 1001))

    source = "https://arxiv.org/pdf/quant-ph/0311113v3"
    metrics = dict(
        paper_reproduced=False,
        fig1_summary=summary,
        interacting_ground_state_endpoints_N8_c0_1=gs_endpoints,
        fig2_switching=switch_rows,
        two_oscillators_c0_4=dict(max_E_N_direct_coupling=mx_direct, max_E_N_spring_model=mx_spring, paper_claim="> 0.6"),
        figure_status=dict(
            fig1=dict(status="computed_without_paper_curve_comparison", source=source + "#page=2",
                      periodic_window=[0, 40], open_window=[0, 50], sample_step=0.025,
                      csv_periodic_data_through=50),
            fig2=dict(status="local_scan_without_paper_curve_comparison", source=source,
                      protocol="Linear ramps; sample through 50 time units after each ramp.",
                      sample_step=0.025),
            fig3=dict(status="not_computed", reason="Finite-temperature and finite-Q bath dynamics are absent."),
        ),
        local_checks=dict(
            direct_coupling_threshold=dict(
                source=source, criterion="E_N > 0.6", simulated_max=mx_direct,
                log_base="e", window=[0, 10], sample_step=0.01, passed=mx_direct > 0.6),
        ),
        note="Natural-log units. Exact sudden-switch and post-ramp evolution; midpoint ramp substeps of at most 0.005.",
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
            periodic = [r for r in sub if r["t"] <= periodic_times[-1]]
            ax1.plot([r["t"] for r in periodic], [r["E_periodic"] for r in periodic],
                     color=col, lw=1.2, label=f"Periodic c={c}")
            ax1.plot([r["t"] for r in sub], [r["E_open"] for r in sub], color=col, ls="--", lw=1.1)
        ax1.set(xlabel="t", ylabel="Logarithmic negativity E_N", title="Eisert et al. Fig. 1: N=8 chains")
        ax1.legend(fontsize=8)
        ax2.plot([r["switching_time"] for r in switch_rows], [r["max_E_N"] for r in switch_rows], "bo-", lw=1.3)
        ax2.axvline(1.0, color="gray", ls=":", lw=0.9)
        ax2.set(xlabel="Switching time t'", ylabel="Max endpoint E_N", title="Fig. 2 local scan: open chain N=8, c=0.1")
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
