"""Sorensen & Molmer, PRA 62, 022311 (2000): entanglement and gates with ions in thermal motion."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tarfile

import numpy as np
from scipy.special import eval_genlaguerre, eval_laguerre

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/sorensen-molmer-gate-20261219"
REFERENCE = BASE / "reference.csv"
# Gnuplot 3.7 integer coordinate calibration (tick marks in ours.eps / ld.eps).
OURS_X0, OURS_X4000 = 1043.0, 3810.0
OURS_Y0, OURS_Y1 = 1060.0, 2664.0
LD_X0, LD_X3 = 350.0, 2354.0
LD_Y05, LD_Y10 = 300.0, 1563.0
SOURCE_SHA = "4b383d090009b9c65b8c57873009db2ad331f17fbd28ce486921b72266bcd88b"


def phase_space_path(t, nu=1.0, delta=0.9, eta=0.1, Omega=0.1):
    """Eq. (fga): F(t), G(t), A(t) in the Lamb-Dicke RWA interaction picture."""
    d = nu - delta
    F = -math.sqrt(2.0) * eta * Omega / d * np.sin(d * t)
    G = -math.sqrt(2.0) * eta * Omega / d * (1.0 - np.cos(d * t))
    A = -(eta * Omega) ** 2 / d * (t - np.sin(2.0 * d * t) / (2.0 * d))
    return F, G, A


def two_ion_density(t, nu=1.0, delta=0.9, eta=0.1, Omega=0.1, nbar=2.0):
    """Eq. (density): rho_gg,gg, rho_ee,ee and rho_gg,ee averaged over a thermal motional state."""
    t_arr = np.atleast_1d(np.asarray(t, dtype=float))
    ns = np.arange(0, 100)
    P = (nbar / (1.0 + nbar)) ** ns / (1.0 + nbar)
    F, G, A = phase_space_path(t_arr, nu, delta, eta, Omega)
    s = F * F + G * G
    phase = A + 0.5 * F * G
    L1 = eval_laguerre(ns[:, None], s[None, :] / 2.0)
    L2 = eval_laguerre(ns[:, None], 2.0 * s[None, :])
    w1 = P[:, None] * np.exp(-s[None, :] / 4.0) * L1
    w2 = P[:, None] * np.exp(-s[None, :]) * L2
    gg = 3.0 / 8.0 + 0.5 * np.sum(w1 * np.cos(phase)[None, :], axis=0) + 0.125 * np.sum(w2, axis=0)
    ee = 3.0 / 8.0 - 0.5 * np.sum(w1 * np.cos(phase)[None, :], axis=0) + 0.125 * np.sum(w2, axis=0)
    ge = (0.125 * (1.0 - np.sum(w2, axis=0))
          - 0.5j * np.sum(w1 * np.sin(phase)[None, :], axis=0))
    if np.ndim(t) == 0:
        return float(gg[0]), float(ee[0]), complex(ge[0])
    return gg, ee, ge


def epr_fidelity(gg, ee, ge):
    """F = <Psi_max|rho|Psi_max> with |Psi_max> = (|gg> - i|ee>)/sqrt(2)."""
    return 0.5 * (gg + ee) + np.imag(ge)


def gate_time_us(nu_over_2pi_khz, omega_ratio, eta=0.1, K=1):
    """Eq. (tid): tau = pi/(eta*Omega) * sqrt(K), converted to microseconds."""
    nu_rad = 2.0 * math.pi * nu_over_2pi_khz * 1e3
    Omega = omega_ratio * nu_rad
    return 1e6 * math.pi / (eta * Omega) * math.sqrt(K)


def effective_rabi_ratio(ns, eta):
    """Eq. (omegan): tilde_Omega_n / tilde_Omega in the Lamb-Dicke expansion."""
    ns = np.asarray(ns)
    L_n = eval_genlaguerre(ns, 1, eta * eta)
    L_prev = np.zeros_like(L_n, dtype=float)
    L_prev[1:] = eval_genlaguerre(ns[:-1], 1, eta * eta)
    ratio = L_n * L_n / (ns + 1.0) - L_prev * L_prev / np.maximum(ns, 1)
    return math.exp(-eta * eta) * ratio


def lamb_dicke_fidelity(omega_t, nbar=5.0, eta=0.20, n_max=250):
    """Eq. (fidelld) with horizontal axis in units of |tilde_Omega| t."""
    ns = np.arange(0, n_max)
    P = (nbar / (1.0 + nbar)) ** ns / (1.0 + nbar)
    ratio = effective_rabi_ratio(ns, eta)
    omega_t = np.asarray(omega_t, dtype=float)
    if omega_t.ndim == 0:
        return 0.5 + 0.5 * float(np.sum(P * np.sin(ratio * float(omega_t))))
    return 0.5 + 0.5 * np.sum(P[:, None] * np.sin(ratio[:, None] * omega_t[None, :]), axis=0)


def carrier_fidelity(t, N=2, nu=1.0, delta=0.95, eta=0.1, Omega=0.177, nbar=2.0):
    """Eq. (fidelc): 1 - N Omega^2 / (2 delta^2) * (1 - cos(2 delta tau))."""
    return 1.0 - N * Omega * Omega / (2.0 * delta * delta) * (1.0 - np.cos(2.0 * delta * t))


def heating_fidelity_2ion(gamma_tau, K=1, n_th=0.0):
    """Eq. (fidheat2): 3/8 + 1/2 exp(-x) + 1/8 exp(-4x), x = Gamma(1+2 n_th) tau / (4K)."""
    x = gamma_tau * (1.0 + 2.0 * n_th) / (4.0 * K)
    return 3.0 / 8.0 + 0.5 * np.exp(-x) + 0.125 * np.exp(-4.0 * x)


def heating_fidelity_many(N, gamma_tau, K=1, n_th=0.0):
    """Eq. (fidheat): exact binomial double sum for N ions."""
    j = np.arange(N + 1)
    k = np.arange(N + 1)
    b = np.array([math.comb(N, int(v)) for v in j], dtype=float)
    x = gamma_tau * (1.0 + 2.0 * n_th) / (4.0 * K)
    diff2 = (j[:, None] - k[None, :]) ** 2
    return float(np.sum(np.outer(b, b) * np.exp(-diff2 * x)) / (2.0 ** (2 * N)))


def parse_gnuplot(txt):
    curves = []
    for m in re.finditer(r"\b(LT\d+)\s*\n(.*?)\n\s*stroke", txt, re.S):
        body = m.group(2)
        if "show" in body:
            continue
        xs, ys = [], []
        for line in body.strip().splitlines():
            mm = re.match(r"^(-?\d+)\s+(-?\d+)\s+([MLV])$", line.strip())
            if mm:
                a, b, op = int(mm.group(1)), int(mm.group(2)), mm.group(3)
                if op == "M":
                    if xs:
                        curves.append((xs, ys))
                    xs, ys = [a], [b]
                elif op == "L":
                    xs.append(a)
                    ys.append(b)
                else:
                    xs.append(xs[-1] + a)
                    ys.append(ys[-1] + b)
        if xs:
            curves.append((xs, ys))
    return curves


def load_reference(source=None):
    if source:
        with tarfile.open(source) as tf:
            ours = parse_gnuplot(tf.extractfile("ours.eps").read().decode("latin1"))
            ld = parse_gnuplot(tf.extractfile("ld.eps").read().decode("latin1"))
        REFERENCE.parent.mkdir(parents=True, exist_ok=True)
        with REFERENCE.open("w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["figure", "curve", "px", "py"])
            for i, (xs, ys) in enumerate(ours):
                for px, py in zip(xs, ys):
                    wr.writerow(["fig5a_ours", i, px, py])
            for px, py in zip(ld[1][0], ld[1][1]):
                wr.writerow(["fig7_ld_dotted", 0, px, py])
    with REFERENCE.open() as f:
        rows = list(csv.DictReader(f))
    ours = [[] for _ in range(4)]
    ld = []
    for r in rows:
        pt = (int(r["px"]), int(r["py"]))
        if r["figure"] == "fig5a_ours":
            ours[int(r["curve"])].append(pt)
        else:
            ld.append(pt)
    return ours, ld


def run(output, source=None, plot=False):
    ours_curves, ld_curve = load_reference(source)
    stats = []
    comp_rows = []
    # Fig. 5(a): delta=0.9 nu, eta=0.1, Omega=0.1 nu, nbar=2.
    # In the EPS file the curve order is gg,gg; ee,ee; Re(rho_gg,ee); Im(rho_gg,ee).
    names = ("rho_gg,gg", "rho_ee,ee", "Re rho_gg,ee", "Im rho_gg,ee")
    for idx, pts in enumerate(ours_curves):
        diffs = []
        for px, py in pts:
            t = (px - OURS_X0) / (OURS_X4000 - OURS_X0) * 4000.0
            val = (py - OURS_Y0) / (OURS_Y1 - OURS_Y0)
            gg, ee, ge = two_ion_density(t)
            calc = float((gg, ee, ge.real, ge.imag)[idx])
            diffs.append(calc - val)
            comp_rows.append(dict(figure="fig5a", curve=names[idx], x=t, paper=val, computed=calc, diff=calc - val))
        stats.append(dict(figure="fig5a", curve=names[idx], points=len(diffs),
                          max_abs=float(np.max(np.abs(diffs))), rmse=float(np.sqrt(np.mean(np.square(diffs))))))

    # Fig. 7: nbar=5, eta=0.20; dotted curve is Eq. (fidelld) with x-axis 0..3 in |tilde_Omega| t.
    ld_diffs = []
    for px, py in ld_curve:
        wt = (px - LD_X0) / (LD_X3 - LD_X0) * 3.0
        val = 0.5 + (py - LD_Y05) / (LD_Y10 - LD_Y05) * 0.5
        calc = float(lamb_dicke_fidelity(wt))
        ld_diffs.append(calc - val)
        comp_rows.append(dict(figure="fig7_ld", curve="Eq_fidelld", x=wt, paper=val, computed=calc, diff=calc - val))
    stats.append(dict(figure="fig7_ld", curve="Eq_fidelld", points=len(ld_diffs),
                      max_abs=float(np.max(np.abs(ld_diffs))), rmse=float(np.sqrt(np.mean(np.square(ld_diffs))))))
    wt_grid = np.linspace(0.0, 3.0, 3001)
    ld_grid = lamb_dicke_fidelity(wt_grid)
    ld_peak_f = float(np.max(ld_grid))
    ld_peak_t = float(wt_grid[int(np.argmax(ld_grid))])

    # Table I: gate times in microseconds for K=1, eta=0.1.
    table1_calc = [[gate_time_us(f, w) for f in (500, 1000, 10000)] for w in (0.05, 0.10, 0.20)]
    table1_paper = [[200.0, 100.0, 10.0], [100.0, 50.0, 5.0], [50.0, 25.0, 2.5]]
    table1_err = max(abs(table1_calc[i][j] - table1_paper[i][j]) for i in range(3) for j in range(3))

    # K=2 fast-gate condition and Bell-state fidelity at the ideal closure time.
    nu, delta, eta = 1.0, 0.95, 0.1
    Omega_exact = (nu - delta) / (2.0 * math.sqrt(2.0) * eta)
    K2 = 0.25 / (eta * Omega_exact / (nu - delta)) ** 2
    tau_K2 = 2.0 * 2.0 * math.pi / (nu - delta)
    gg2, ee2, ge2 = two_ion_density(tau_K2, nu=nu, delta=delta, eta=eta, Omega=Omega_exact, nbar=2.0)
    fid_K2 = float(epr_fidelity(gg2, ee2, ge2))

    # Eq. (fidheat2) vs exact Eq. (fidheat) for N=2, and Eq. (fidheatmany) bound.
    xs = np.linspace(0.0, 1.2, 241)
    heat_exact = np.array([heating_fidelity_many(2, x) for x in xs])
    heat_2ion = heating_fidelity_2ion(xs)
    heat_many_approx = 1.0 / np.sqrt(1.0 + 2.0 * (xs / 4.0))
    heat_2_err = float(np.max(np.abs(heat_exact - heat_2ion)))
    mask = heat_exact > 0.5
    heat_many_max_dev = float(np.max(np.abs(heat_exact[mask] - heat_many_approx[mask])))

    for curve in stats:
        scale = 2 * (LD_Y10 - LD_Y05) if curve["figure"] == "fig7_ld" else OURS_Y1 - OURS_Y0
        curve["max_eps_units"] = curve["max_abs"] * abs(scale)
    passed = (all(s["max_eps_units"] <= 5 for s in stats) and table1_err <= 1e-11
              and abs(K2 - 2.0) < 1e-12 and abs(fid_K2 - 1.0) <= 1e-11
              and abs(ld_peak_f - 0.92) < 0.005 and 1.85 <= ld_peak_t <= 2.10
              and heat_2_err < 1e-12 and heat_many_max_dev < 0.02)
    metrics = dict(
        paper_reproduced=False,
        local_checks_passed=bool(passed),
        curve_stats=stats,
        fig7_peak=dict(max_fidelity=ld_peak_f, at_tilde_Omega_t=ld_peak_t),
        table1_us=table1_calc,
        table1_max_err_us=table1_err,
        fast_gate_K2=dict(Omega_over_nu=Omega_exact, K=K2, nu_tau=tau_K2, epr_fidelity=fid_K2),
        carrier_mean_infidelity_fig6=2 * 0.177 ** 2 / (2 * 0.95 ** 2),
        heating_checks=dict(two_ion_exact_vs_closed_max_err=heat_2_err,
                            many_ion_gaussian_approx_max_dev_for_F_above_0_5=heat_many_max_dev),
        note=("图 5(a) 与图 7 按 gnuplot 整数坐标标定；图 5(b) 快门的完整非 Lamb-Dicke 数值积分"
              "与 Lamb-Dicke RWA 解析式存在已知偏离，不混入本判定。"),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["figure", "curve", "x", "paper", "computed", "diff"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(comp_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
        ts = np.linspace(0, 4000, 1000)
        gg, ee, ge = two_ion_density(ts)
        colors = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]
        for idx, pts in enumerate(ours_curves):
            px = [p[0] for p in pts[::8]]
            py = [(p[1] - OURS_Y0) / (OURS_Y1 - OURS_Y0) for p in pts[::8]]
            axes[0].plot([(x - OURS_X0) / (OURS_X4000 - OURS_X0) * 4000 for x in px], py, ".", ms=2, color=colors[idx], alpha=0.5)
        axes[0].plot(ts, gg, color=colors[0], lw=1.0, label="rho_gg,gg")
        axes[0].plot(ts, ee, color=colors[1], lw=1.0, label="rho_ee,ee")
        axes[0].plot(ts, ge.real, color=colors[2], lw=1.0, label="Re rho_gg,ee")
        axes[0].plot(ts, ge.imag, color=colors[3], lw=1.0, label="Im rho_gg,ee")
        axes[0].set(xlabel="nu t", ylabel="Matrix element", title="Sorensen & Molmer Fig. 5(a)")
        axes[0].legend(fontsize=8)
        axes[1].plot([(p[0] - LD_X0) / (LD_X3 - LD_X0) * 3.0 for p in ld_curve[::3]], [0.5 + (p[1] - LD_Y05) / (LD_Y10 - LD_Y05) * 0.5 for p in ld_curve[::3]], "k.", ms=2, label="EPS dotted")
        axes[1].plot(wt_grid, ld_grid, "r-", lw=1.2, label="Eq. (fidelld)")
        axes[1].set(xlabel="tilde_Omega t", ylabel="EPR population / fidelity", title="Fig. 7: non-Lamb-Dicke limit")
        axes[1].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(output.with_name("comparison.png"), dpi=150)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=BASE / "metrics.json")
    ap.add_argument("--source", type=Path)
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    res = run(args.output, source=args.source, plot=args.plot)
    print(json.dumps(res, ensure_ascii=False, indent=2))
