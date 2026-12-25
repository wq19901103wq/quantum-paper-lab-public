"""Eisert, Plenio, Bose & Hartley, PRL 93, 190402 (2004): entanglement in NEMS chains."""
import argparse
import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/eisert-nems-entanglement-20261220"

# Fig. 1 / Fig. 3 of the arXiv source are MATLAB vector EPS files. Each of the
# three c-families is drawn as a 1001-point polyline; the noisy figures draw a
# second branch per family whose meaning the paper does not state (it takes
# negative values, so it cannot be a logarithmic negativity).
EPS_SHA256 = {
    "Circulant.eps": "a8458daefa158f91f373f97e18e9a77960b30d3f944a9b6d9e27e4f1975bcb6c",
    "Open.eps": "7302452a79d51c2e43b28c3a17a0437c6e49f927d5a3140579d5ae43ce09234a",
    "CirculantNoisy.eps": "e5935f102469b74fb5521633af4d82c957ecd8609e2a3c59c458c3cebeaec834",
    "OpenNoisy.eps": "7b1ebf2a56422cca08e353e16395688154c032ce39d7aa9da14d59947c17ffa0",
}
# Axis calibration from the inward tick marks (x ticks 0..50, y ticks 0..0.25).
EPS_CAL = {"x0": 900.0, "x_scale": (6263.0 - 900.0) / 50.0,
           "y0": 4614.0, "y_scale": (4614.0 - 389.0) / 0.25}
FIG3_Q = 1000.0
FIG3_NBAR_5GHZ_10MK = 3.789e-11  # h*5GHz/(kB*10mK) = 24.00 -> nbar = 1/(e^24-1)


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


def parse_matlab_eps_curves(raw, name):
    """Extract the three c-family curves of a MATLAB EPS figure.

    Returns a list of dicts (one per grey shade, brightest first = c=0.3)
    with per-x-grid upper/lower branch values: the polylines carry two y
    values at each x grid point whose identity the paper does not state.
    """
    if hashlib.sha256(raw).hexdigest() != EPS_SHA256[name]:
        raise ValueError(f"{name} does not match the published arXiv source")
    txt = raw.decode("latin-1")
    body = txt[txt.index("%%EndProlog"):]
    tokens = body.replace("\n", " ").split()
    colortable = {}
    for m in re.finditer(r"/(c\d+) \{ ([\d.]+) ([\d.]+) ([\d.]+) sr\}", txt):
        colortable[m.group(1)] = tuple(float(m.group(k)) for k in (2, 3, 4))
    segments = defaultdict(list)
    color = None
    stack = []
    cur = None

    def close():
        nonlocal cur
        if cur is not None and len(cur) >= 2:
            segments[color].append(cur)
        cur = None

    num = re.compile(r"[-+]?\d+$")
    for tok in tokens:
        if tok in colortable:
            close()
            color = colortable[tok]
        elif tok == "MP":
            close()
            n = int(stack[-1])
            y0, x0 = float(stack[-2]), float(stack[-3])
            pairs = stack[:-3]
            segs = [(float(pairs[2 * k]), float(pairs[2 * k + 1])) for k in range(len(pairs) // 2)]
            if len(segs) != n - 1:
                raise ValueError(f"{name}: malformed MP block")
            # The MathWorks macro /MP {3 1 roll moveto 1 sub {rlineto} repeat}
            # consumes the displacement pairs LIFO: rlineto pops dy then dx from
            # the top of the stack, so the last-listed pair is drawn first.
            # This order is confirmed by causality: the textual order makes the
            # periodic-chain E_N nonzero at t=0.1, before the propagation time
            # t0 > 0, which is impossible.
            cur = [(x0, y0)]
            for dx, dy in reversed(segs):
                cur.append((cur[-1][0] + dx, cur[-1][1] + dy))
            stack = []
        elif tok == "AP":
            n = int(stack[-1])
            pairs = stack[:-1]
            segs = [(float(pairs[2 * k]), float(pairs[2 * k + 1])) for k in range(len(pairs) // 2)]
            if len(segs) != n or cur is None:
                raise ValueError(f"{name}: malformed AP block")
            for dx, dy in reversed(segs):
                cur.append((cur[-1][0] + dx, cur[-1][1] + dy))
            stack = []
        elif num.match(tok) or re.fullmatch(r"[\d.]+", tok):
            stack.append(tok)
        else:
            if tok in ("stroke", "fill", "DP", "PP", "gr", "gs"):
                close()
            stack = []
    close()

    def to_data(pts):
        return [((px - EPS_CAL["x0"]) / EPS_CAL["x_scale"],
                 (EPS_CAL["y0"] - py) / EPS_CAL["y_scale"]) for px, py in pts]

    families = []
    for color_key, segs in segments.items():
        if color_key is None or color_key == (0.0, 0.0, 0.0):
            continue
        # Each family is drawn as one long fill-boundary polyline; shorter
        # segments of the same color (chunk re-draws, edge outlines) are
        # ignored by taking the longest polyline only.
        main = max(segs, key=len)
        data = to_data(main)
        grid = defaultdict(list)
        for x, y in data:
            if 0.0 <= x <= 50.0:
                grid[round(x * 10) / 10].append(y)
        xs = sorted(grid)
        if len(xs) < 100:
            continue
        upper = [max(grid[x]) for x in xs]
        lower = [min(grid[x]) for x in xs]
        families.append({
            "color": list(color_key),
            "x": xs,
            "upper_branch": upper,
            "lower_branch": lower,
            "upper_max": float(max(upper)),
            "lower_max": float(max(lower)),
            "lower_min": float(min(lower)),
        })
    families.sort(key=lambda f: -f["upper_max"])
    if len(families) != 3:
        raise ValueError(f"{name}: expected 3 curve families, got {len(families)}")
    return families


def damped_quench_G(K, t_max=50.0, dt=0.02, kappa=None, G0=None):
    """Yield the covariance matrix of the damped quench at each time step.

    Zero-temperature local amplitude damping with energy decay rate kappa
    (the paper says the bath coupling is chosen so this rate equals 1/Q):
    both quadrature blocks damp at kappa/2 and the diffusion kappa I keeps
    the vacuum (Gamma = I) steady for an uncoupled oscillator
    (dG/dt = A + A^T + D = 0).
    """
    if kappa is None:
        kappa = 1.0 / FIG3_Q
    n = len(K)
    A = np.block([[-0.5 * kappa * np.eye(n), np.eye(n)],
                  [-K, -0.5 * kappa * np.eye(n)]])
    D = kappa * np.eye(2 * n)

    def rhs(G):
        return A @ G + G @ A.T + D

    G = np.eye(2 * n) if G0 is None else np.array(G0, dtype=float)
    ts = np.arange(0.0, t_max + 1e-12, dt)
    yield ts[0], G
    for k in range(len(ts) - 1):
        k1 = rhs(G)
        k2 = rhs(G + 0.5 * dt * k1)
        k3 = rhs(G + 0.5 * dt * k2)
        k4 = rhs(G + dt * k3)
        G = G + dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
        yield ts[k + 1], G


def damped_quench_en(K, pair, N, t_max=50.0, dt=0.02, kappa=None):
    """Endpoint log-negativity of the damped quench; see damped_quench_G."""
    n = len(K)
    ts, vals = [], []
    for t, G in damped_quench_G(K, t_max=t_max, dt=dt, kappa=kappa):
        ts.append(t)
        vals.append(log_negativity_pair(G, *pair, n))
    return np.array(ts), np.array(vals)


def _first_peak_time(times, values):
    for k in range(1, len(values) - 1):
        if values[k] > 1e-12 and values[k - 1] < values[k] >= values[k + 1]:
            return float(times[k])
    return None


def run(output, plot=False, source=None):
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

    # Fig. 3 assessment (2026-12-25): digitize the arXiv source curves and run
    # the Markovian zero-temperature reference (nbar = 3.8e-11 at 5 GHz/10 mK,
    # so the paper's "non-zero temperature" is physically negligible).
    fig3 = {"nbar_5GHz_10mK": FIG3_NBAR_5GHZ_10MK,
            "nbar_2GHz_10mK": 6.784e-05,
            "markov_kappa": 1.0 / FIG3_Q}
    eps_curves = None
    if source:
        src = Path(source)
        missing = [name for name in EPS_SHA256 if not (src / name).exists()]
        if missing:
            raise FileNotFoundError(f"source directory is missing EPS files: {missing}")
        eps_curves = {}
        for name in EPS_SHA256:
            fams = parse_matlab_eps_curves((src / name).read_bytes(), name)
            eps_curves[name] = fams
        (BASE / "eps-curves.json").write_text(json.dumps(eps_curves, ensure_ascii=False, indent=1))
    elif (BASE / "eps-curves.json").exists():
        eps_curves = json.loads((BASE / "eps-curves.json").read_text())
    markov_rows = []
    if eps_curves is not None:
        for fig_name, K_flag, pair in (("Circulant", True, (0, 4)), ("Open", False, (0, 7))):
            for c, fam in zip((0.3, 0.2, 0.1), eps_curves[f"{fig_name}.eps"]):
                noisy = eps_curves[f"{fig_name}Noisy.eps"][(0.3, 0.2, 0.1).index(c)]
                ts_m, en_m = damped_quench_en(chain_K(8, c, periodic=K_flag), pair, 8)
                sim_on_grid = np.interp(fam["x"], ts_m, en_m)
                noisy_on_grid = np.interp(fam["x"], noisy["x"], noisy["upper_branch"])
                diff_upper = np.abs(sim_on_grid - np.array(fam["upper_branch"]))
                diff_noisy = np.abs(sim_on_grid - noisy_on_grid)
                markov_rows.append(dict(
                    figure=fig_name, c=c,
                    paper_clean_upper_max=fam["upper_max"],
                    paper_noisy_upper_max=noisy["upper_max"],
                    paper_noisy_lower_min=noisy["lower_min"],
                    markov_peak=float(en_m.max()), markov_end=float(en_m[-1]),
                    mean_abs_diff_vs_clean_upper=float(diff_upper.mean()),
                    mean_abs_diff_vs_noisy_upper=float(diff_noisy.mean()),
                ))
        fig3["markov_reference"] = markov_rows
    fig3["status"] = (
        "not_reproducible_from_paper_text: the bath model is specified only as M appended Ohmic modes "
        "with coupling zeta chosen so the energy decay rate equals 1/Q; M, the cutoff Lambda, the "
        "zeta(Q) calibration and the bath realization are not given (an internal note quotes "
        "zeta=8e-6 for Q=1e4 with 20 oscillators, a different configuration). Each c-family is a "
        "plain area fill from zero up to its E_N curve; the earlier negative-lower-edge reading "
        "was an artifact of parsing the polyline in textual order. The caption declares the time "
        "axis rescaled. The "
        "Markovian zero-temperature reference below fixes the physics the figure does specify "
        "(Q=1e3; at 5 GHz/10 mK nbar=3.8e-11 so temperature is negligible): reference peaks "
        "0.181/0.138/0.065 (periodic) and 0.181/0.133/0.067 (open) against digitized 0.211/0.148/0.037 "
        "and 0.208/0.138/0.043 - same order of magnitude but not a pointwise match (c=0.3/0.2 "
        "lower by 4-14%, c=0.1 higher by 58-77%), so matching the figure would require the "
        "unspecified bath parameters. Marked as missing conditions, not as a paper discrepancy."
    )

    source_url = "https://arxiv.org/pdf/quant-ph/0311113v3"
    metrics = dict(
        paper_reproduced=False,
        fig1_summary=summary,
        fig3_assessment=fig3,
        interacting_ground_state_endpoints_N8_c0_1=gs_endpoints,
        fig2_switching=switch_rows,
        two_oscillators_c0_4=dict(max_E_N_direct_coupling=mx_direct, max_E_N_spring_model=mx_spring, paper_claim="> 0.6"),
        figure_status=dict(
            fig1=dict(status="computed_without_paper_curve_comparison", source=source_url + "#page=2",
                      periodic_window=[0, 40], open_window=[0, 50], sample_step=0.025,
                      csv_periodic_data_through=50),
            fig2=dict(status="local_scan_without_paper_curve_comparison", source=source_url,
                      protocol="Linear ramps; sample through 50 time units after each ramp.",
                      sample_step=0.025),
            fig3=dict(status="missing_conditions",
                      reason=fig3["status"]),
        ),
        local_checks=dict(
            direct_coupling_threshold=dict(
                source=source_url, criterion="E_N > 0.6", simulated_max=mx_direct,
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
    ap.add_argument("--source", type=Path, default=None,
                    help="directory with the arXiv source EPS files")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, plot=args.plot, source=args.source)
    print(json.dumps(res, ensure_ascii=False, indent=2))
