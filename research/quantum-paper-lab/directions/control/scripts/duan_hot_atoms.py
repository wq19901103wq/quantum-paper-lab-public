"""PRA 67, 032305 (2003), Figs. 2–8 and noise estimates for hot trapped atoms."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tarfile

import numpy as np
from scipy.integrate import cumulative_trapezoid, solve_ivp

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"results/duan-hot-2003-20261219"
REFERENCE = BASE/"reference.csv"
SOURCE_SHA = "448b84b6a642687348de13ba32d2130759625c71f16605bf4764e0ada720fa17"
# Axis limits (x_max in units of 1/kappa, y_min, y_max) read from the EPS tick marks.
AXES = {
    2: (20.0, 0.0, 0.16),
    3: (5.0, 0.0, 0.14),
    4: (6.0, 0.0, 0.35),
    5: (30.0, -0.15, 0.20),
    6: (20.0, 0.0, 0.18),
    7: (20.0, -0.20, 0.20),
    8: (20.0, -0.05, 0.20),
}
# Peak ratio Omega_m / g inferred from the ideal dashed curves in Figs. 2, 3, 5, 7, 8.
# Captions of Figs. 2–5 omit this value; Fig. 6 states (g, Omega_m) = (3k, 15k), (6k, 30k), (6k, 15k).
INFERRED_UM = {2: 3.0, 3: 20.0, 5: 2.0, 6: 5.0, 7: 5.0, 8: 5.0}
# CorelDRAW polyline width is 0.49975 EPS pt on a 352.08 pt y-axis.
HALF_LINE_PT = 0.49975 / 2


def write_table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def ideal_pulse(t, T, um):
    """Equation (18) with kappa=1 and Gaussian alpha(t) of width t_w=T/5."""
    u = um*np.exp(-(t-T/2)**2/(T/5)**2)
    s2 = u*u/(1+u*u)
    cd = np.exp(-0.5*cumulative_trapezoid(s2, t, initial=0))
    f = u/np.sqrt(1+u*u)*cd
    return f/np.sqrt(np.trapz(f*f, t))


def simulate(g, um, T, gamma_s=1.0, delta=0.0, n_modes=600, bandwidth=30.0,
             omega_m=None, moving=False, gauss_moving=False, phi0=0.0):
    """Integrate Eqs. (20)–(23) for stationary or moving atom in units of kappa=1.

    moving=False: stationary atom with Gaussian driving of peak Omega_m = g*um.
    moving=True: g(t) = 6k sin(4 pi t/T + phi0); present scheme keeps Omega = um*g(t),
    while usual scheme fixes Omega_m = omega_m (with optional Gaussian envelope).
    """
    dw = 2*bandwidth/n_modes
    kp = math.sqrt(dw/(2*math.pi))
    omegas = (np.arange(n_modes)-(n_modes-1)/2)*dw
    if omega_m is None:
        omega_m = g*um

    def rhs(t, y):
        cd, cb, ce = y[:3]
        cj = y[3:]
        if not moving:
            u = um*math.exp(-(t-T/2)**2/(T/5)**2)
            du = u*(-2*(t-T/2)/(T/5)**2)
            theta = math.atan(u)
            dtheta = du/(1+u*u)
            st, ct = math.sin(theta), math.cos(theta)
            w = g/ct
        else:
            g_t = g*math.sin(4*math.pi*t/T + phi0)
            om_t = omega_m*math.sin(4*math.pi*t/T + phi0)
            dom = omega_m*(4*math.pi/T)*math.cos(4*math.pi*t/T + phi0)
            dg = g*(4*math.pi/T)*math.cos(4*math.pi*t/T + phi0)
            if gauss_moving:
                fac = math.exp(-(t-T/2)**2/(T/5)**2)
                dom = dom*fac + om_t*(-2*(t-T/2)/(T/5)**2)
                om_t *= fac
            w = max(math.hypot(g_t, om_t), 1e-15)
            st, ct = om_t/w, g_t/w
            dtheta = (g_t*dom-om_t*dg)/(w*w) if w > 1e-12 else 0.0
        s = np.sum(cj)
        dcd = -dtheta*cb-kp*st*s
        dcb = dtheta*cd-1j*w*ce+kp*ct*s
        dce = (-1j*delta-gamma_s/2)*ce-1j*w*cb
        dcj = -1j*omegas*cj+kp*st*cd-kp*ct*cb
        return np.concatenate(([dcd, dcb, dce], dcj))

    y0 = np.zeros(3+n_modes, dtype=complex)
    y0[0] = 1.0
    sol = solve_ivp(rhs, (0, T), y0, method="DOP853", rtol=1e-9, atol=1e-11,
                    dense_output=True)
    cd, cb, ce = sol.y[:3, -1]
    cj = sol.y[3:, -1]
    p_spon = 1-float(abs(cd)**2+abs(cb)**2+abs(ce)**2+np.sum(abs(cj)**2))
    p_tran = float(abs(cd)**2+abs(cb)**2+abs(ce)**2)
    t = np.linspace(0, T, 2001)
    # Discrete version of Eq. (17); kappa=1 so |f| has units of sqrt(kappa).
    f_real = math.sqrt(dw/(2*math.pi))*(np.exp(-1j*np.outer(t-T, omegas)) @ cj)
    f_id = ideal_pulse(t, T, um)
    norm = math.sqrt(float(np.trapz(abs(f_real)**2, t))*float(np.trapz(f_id*f_id, t)))
    p_mis = float(abs(1-np.trapz(np.conj(f_real)*f_id, t)/norm))
    return dict(t=t, f_real=f_real, f_id=f_id, p_spon=p_spon, p_tran=p_tran, p_mis=p_mis)


def dash_kind(line):
    if "12 12" in line:
        return "dashed"
    if "[]" in line:
        return "solid"
    return "dashdot"


def calibrate(fig, x_eps, y_eps):
    """Map CorelDRAW EPS coordinates to paper axes."""
    x_max, y_min, y_max = AXES[fig]
    if fig == 4:
        x = 1.0+(x_eps-91.944)/89.136
    else:
        x = (x_eps-91.944)/(538.272-91.944)*x_max
    y = y_min+(y_eps-227.52)/(579.60-227.52)*(y_max-y_min)
    return x, y


def extract_reference(archive):
    """Read vector curves and Fig. 4 circles from quant-ph/0208051 without running PS."""
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Expected the quant-ph/0208051 source archive")
    rows = []
    with tarfile.open(archive, "r:gz") as tar:
        for fig in range(2, 9):
            text = tar.extractfile(f"d65p{fig}.eps").read().decode("latin1")
            if "91.94400 227.52000 m" not in text or "538.27200 579.60000" not in text:
                raise ValueError(f"Unexpected axis frame in Fig. {fig}")
            groups = {}
            circles = []
            for block in text.split("@rax %Note: Object")[1:]:
                m = re.search(r"([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+) @E\s*\n([^\n]*)\n", block)
                if not m:
                    continue
                x0, y0, x1, y1 = map(float, m.groups()[:4])
                line = m.group(5)
                pts = re.findall(r"^([\d.]+) ([\d.]+) [mL]$", block, re.M)
                if len(pts) > 20:
                    arr = np.array(pts, dtype=float)
                    flat = (arr[:, 1].max()-arr[:, 1].min() < 2.0)
                    groups.setdefault((dash_kind(line), flat), []).append(arr)
                elif fig == 4 and 1 <= len(pts) <= 20:
                    if 85 <= x0 and x1 <= 545 and y0 >= 230 and y1 <= 580:
                        if 5 < (x1-x0) < 7 and abs((x1-x0)-(y1-y0)) < 0.2:
                            circles.append(((x0+x1)/2, (y0+y1)/2))
            if fig == 4:
                if len(circles) != 6:
                    raise ValueError("Expected six circles in Fig. 4")
                for i, (cx, cy) in enumerate(sorted(circles)):
                    gx, ps = calibrate(fig, cx, cy)
                    rows.append(dict(figure=4, curve=f"circle_{i+1}", style="circle",
                                     x=gx, y=ps, x_eps=cx, y_eps=cy))
            for (kind, flat), segs in sorted(groups.items()):
                # CorelDRAW splits long curves at x=191.664 and 364.896 with shared endpoints.
                merged = []
                for arr in sorted(segs, key=lambda a: len(a)):
                    for i, chain in enumerate(merged):
                        if np.allclose(arr[0], chain[-1], atol=0.01):
                            merged[i] = np.vstack([chain, arr[1:]])
                            break
                        if np.allclose(arr[-1], chain[0], atol=0.01):
                            merged[i] = np.vstack([arr[:-1], chain])
                            break
                    else:
                        merged.append(arr)
                for _ in range(3):
                    again = []
                    for arr in merged:
                        for i, chain in enumerate(again):
                            if np.allclose(arr[0], chain[-1], atol=0.01):
                                again[i] = np.vstack([chain, arr[1:]])
                                break
                            if np.allclose(arr[-1], chain[0], atol=0.01):
                                again[i] = np.vstack([arr[:-1], chain])
                                break
                        else:
                            again.append(arr)
                    merged = again
                merged.sort(key=lambda a: (a[0, 0], -len(a)))
                unique = []
                for arr in merged:
                    if not any(len(arr) == len(u) and np.allclose(arr, u) for u in unique):
                        unique.append(arr)
                merged = unique
                for idx, arr in enumerate(merged):
                    style = "flat" if flat else kind
                    x, y = calibrate(fig, arr[:, 0], arr[:, 1])
                    for xi, yi, xe, ye in zip(x, y, arr[:, 0], arr[:, 1]):
                        rows.append(dict(figure=fig, curve=f"{style}_{idx}", style=style,
                                         x=xi, y=yi, x_eps=xe, y_eps=ye))
    return rows


def load_reference():
    with REFERENCE.open() as f:
        return [dict(r, figure=int(r["figure"]), x=float(r["x"]), y=float(r["y"]),
                     x_eps=float(r["x_eps"]), y_eps=float(r["y_eps"]))
                for r in csv.DictReader(f)]


def curves_by_name(ref):
    out = {}
    for r in ref:
        out.setdefault((r["figure"], r["curve"]), []).append((r["x"], r["y"]))
    return {k: (np.array([p[0] for p in v]), np.array([p[1] for p in v]))
            for k, v in out.items()}


def display_scale(T):
    """Inferred 256-point normalization convention used by the authors' plotting scripts."""
    return math.sqrt(T/255.0)


def run(output, source=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        ref_rows = extract_reference(source)
        write_table(output.with_name("reference.csv"), ref_rows)
        ref = load_reference()
    else:
        ref = load_reference()
    curves = curves_by_name(ref)
    curve_rows = []
    fig_stats = {}

    def compare_curve(fig, name, t, values, kind):
        x, y = curves[(fig, name)]
        y_hat = np.interp(x, t, values)
        y_span = AXES[fig][2]-AXES[fig][1]
        half_lw = HALF_LINE_PT/(579.60-227.52)*y_span
        one_px = 1.0/(579.60-227.52)*y_span
        err = y_hat-y
        stat = dict(kind=kind, n=len(x), rmse=float(np.sqrt(np.mean(err*err))),
                    max_abs=float(np.max(np.abs(err))), half_linewidth=half_lw,
                    within_half_linewidth=int(np.sum(np.abs(err) <= half_lw)),
                    within_1pt=int(np.sum(np.abs(err) <= one_px)))
        fig_stats[f"fig{fig}_{name}"] = stat
        for xi, yi, yh in zip(x, y, y_hat):
            curve_rows.append(dict(figure=fig, curve=name, kind=kind, x=xi,
                                   paper=yi, computed=yh, delta=yh-yi))
        return stat

    scalar_rows = []
    sims = {}

    def get_sim(key, **kw):
        if key not in sims:
            sims[key] = simulate(**kw)
        return sims[key]

    # Ideal adiabatic curves (Eq. 18) in Figs. 2, 3, 5, 7, 8.
    for fig, name in ((2, "dashed_0"), (3, "dashed_0"), (5, "dashed_0"),
                      (7, "dashed_0"), (8, "dashed_0")):
        T, _, _ = AXES[fig]
        t = np.linspace(0, T, 40001)
        um = INFERRED_UM[fig]
        f_id = ideal_pulse(t, T, um)*display_scale(T)
        compare_curve(fig, name, t, f_id, "ideal")

    # Real stationary-atom curves in Figs. 2, 3, 5, 6.
    s2 = get_sim("fig2", g=3.0, um=3.0, T=20.0)
    compare_curve(2, "solid_0", s2["t"], np.abs(s2["f_real"])*display_scale(20.0), "exact")
    s3 = get_sim("fig3", g=3.0, um=20.0, T=5.0)
    compare_curve(3, "solid_0", s3["t"], np.abs(s3["f_real"])*display_scale(5.0), "exact")
    s5 = get_sim("fig5", g=3.0, um=2.0, T=30.0, delta=1.0)
    compare_curve(5, "solid_0", s5["t"], np.abs(s5["f_real"])*display_scale(30.0), "exact")
    compare_curve(5, "solid_1", s5["t"], np.angle(s5["f_real"])/(math.pi/2)*display_scale(30.0),
                  "exact_phase")
    s6a = get_sim("fig6a", g=3.0, um=5.0, T=20.0)
    s6b = get_sim("fig6b", g=6.0, um=5.0, T=20.0)
    s6c = get_sim("fig6c", g=6.0, um=2.5, T=20.0)
    compare_curve(6, "solid_0", s6a["t"], np.abs(s6a["f_real"])*display_scale(20.0), "exact")
    compare_curve(6, "dashed_0", s6b["t"], np.abs(s6b["f_real"])*display_scale(20.0), "exact")

    # Moving-atom curves in Figs. 7 and 8.
    m7 = [get_sim(f"fig7_{i}", g=6.0, um=5.0, T=20.0, moving=True,
                  omega_m=30.0, phi0=phi) for i, phi in enumerate((0.0, math.pi/2))]
    compare_curve(7, "solid_0", m7[0]["t"], m7[0]["f_real"].real*display_scale(20.0), "exact")
    compare_curve(7, "dashdot_0", m7[1]["t"], m7[1]["f_real"].real*display_scale(20.0), "exact")
    m8 = [get_sim(f"fig8_{i}", g=6.0, um=5.0, T=20.0, moving=True,
                  omega_m=30.0, phi0=phi) for i, phi in enumerate((0.0, math.pi/2))]
    compare_curve(8, "solid_0", m8[0]["t"], m8[0]["f_real"].real*display_scale(20.0), "exact")
    compare_curve(8, "dashdot_0", m8[1]["t"], m8[1]["f_real"].real*display_scale(20.0), "exact")

    # Fig. 4: six numerical circles and empirical 1/(4 d_sc).
    fig4_errs = []
    for i, g in enumerate((1.0, 2.0, 3.0, 4.0, 5.0, 6.0)):
        sim = get_sim(f"fig4_{i}", g=g, um=2.0, T=30.0)
        _, paper = curves[(4, f"circle_{i+1}")]
        emp = 1.0/(4*g*g)
        row = dict(figure=4, metric=f"P_spon_g{int(g)}", paper=float(paper[0]),
                   computed=sim["p_spon"], delta=sim["p_spon"]-float(paper[0]),
                   tolerance=0.005, passed=abs(sim["p_spon"]-float(paper[0])) <= 0.005)
        scalar_rows.append(row)
        scalar_rows.append(dict(figure=4, metric=f"empirical_g{int(g)}", paper=float(paper[0]),
                                computed=emp, delta=emp-float(paper[0]), tolerance=0.01,
                                passed=abs(emp-float(paper[0])) <= 0.01))
        fig4_errs.append(row["delta"])
    x4, y4 = curves[(4, "dashed_0")]
    emp_err = [abs(1/(4*g*g)-yy) for g, yy in zip(x4, y4)]

    # Text noise probabilities and experimental parameter estimates.
    checks = [
        (2, "text_fig2_P_spon", 0.040, s2["p_spon"], 0.0005),
        (2, "text_fig2_P_tran", 0.0004, s2["p_tran"], 0.00005),
        (2, "text_fig2_P_mis", 0.0018, s2["p_mis"], 0.00005),
        (2, "text_T30_P_spon", 0.0333, get_sim("t30", g=3.0, um=2.0, T=30.0)["p_spon"], 0.00005),
        (2, "text_T30_P_mis", 0.0015, get_sim("t30", g=3.0, um=2.0, T=30.0)["p_mis"], 0.00005),
        (3, "text_fig3_P_spon", 0.36, s3["p_spon"], 0.005),
        (3, "text_fig3_P_tran", 0.032, s3["p_tran"], 0.0005),
        (3, "text_fig3_P_mis", 0.027, s3["p_mis"], 0.0005),
        (5, "text_fig5_P_spon", 0.0333, s5["p_spon"], 0.00005),
        (5, "text_fig5_P_tran", 0.0001, s5["p_tran"], 0.00005),
        (5, "text_fig5_P_mis", 0.0333, s5["p_mis"], 0.0005),
        (6, "text_fig6_first_pair_P_mis_max", 0.002, max(s6a["p_mis"], s6b["p_mis"]), 0.002),
        (6, "text_fig6_third_P_mis", 0.069, s6c["p_mis"], 0.005),
        (7, "text_fig7_avg_P_spon", 0.25, float(np.mean([m["p_spon"] for m in m7])), 0.005),
        (8, "text_fig8_avg_P_mis", 0.011, float(np.mean([m["p_mis"] for m in m8])), 0.0005),
        (8, "text_fig8_avg_P_spon", 0.094, float(np.mean([m["p_spon"] for m in m8])), 0.0005),
    ]
    for fig, metric, paper, val, tol in checks:
        if metric.endswith("_max"):
            passed = val <= paper
            delta = val-paper
        else:
            passed = abs(val-paper) <= tol
            delta = val-paper
        scalar_rows.append(dict(figure=fig, metric=metric, paper=paper, computed=val,
                                delta=delta, tolerance=tol, passed=passed))

    # Experimental parameters in Sec. III D: Caltech and Ref. [18].
    for label, kap, gs, gbar, paper_d, paper_p in (
            ("caltech", 8.0, 5.2, 15.0, 5.4, 0.046),
            ("ref18", 1.25, 6.0, 2.5, 0.83, 0.30)):
        d_sc = gbar*gbar/(kap*gs)
        emp = 1/(4*d_sc)
        sim = get_sim(label, g=gbar/kap, um=2.0, T=30.0, gamma_s=gs/kap)
        scalar_rows.append(dict(figure=0, metric=f"{label}_d_sc", paper=paper_d,
                                computed=d_sc, delta=d_sc-paper_d, tolerance=0.05,
                                passed=abs(d_sc-paper_d) <= 0.05))
        scalar_rows.append(dict(figure=0, metric=f"{label}_empirical_P_spon", paper=paper_p,
                                computed=emp, delta=emp-paper_p, tolerance=0.0005,
                                passed=abs(emp-paper_p) <= 0.0005))
        scalar_rows.append(dict(figure=0, metric=f"{label}_exact_P_spon_diagnostic", paper=paper_p,
                                computed=sim["p_spon"], delta=sim["p_spon"]-paper_p,
                                tolerance=0.01, passed=abs(sim["p_spon"]-paper_p) <= 0.01))

    write_table(output.with_name("curves.csv"), curve_rows)
    write_table(output.with_name("comparison.csv"), scalar_rows)
    ideal_stats = [v for k, v in fig_stats.items() if v["kind"] == "ideal"]
    result = dict(
        paper_id="doi:10.1103/PhysRevA.67.032305",
        inferred_um=INFERRED_UM,
        display_scale_rule="sqrt(T/255)",
        ideal_curves_within_1pt=all(s["within_1pt"] == s["n"] for s in ideal_stats),
        ideal_curves_max_abs=max(s["max_abs"] for s in ideal_stats),
        fig4_circle_max_abs=max(abs(e) for e in fig4_errs),
        fig4_empirical_max_abs=max(emp_err),
        figure_curves=fig_stats,
        scalar_checks={r["metric"]: {k: r[k] for k in ("paper", "computed", "delta", "tolerance", "passed")}
                       for r in scalar_rows},
        paper_reproduced=False,
    )
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ref = curves_by_name(load_reference())
    with path.with_name("curves.csv").open() as f:
        sim_rows = list(csv.DictReader(f))
    grouped = {}
    for r in sim_rows:
        grouped.setdefault((int(r["figure"]), r["curve"]), []).append(
            (float(r["x"]), float(r["computed"]), r["kind"]))
    fig, axes = plt.subplots(2, 4, figsize=(15.5, 6.6), layout="constrained")
    ink, red, blue = "#202f42", "#b93d22", "#107e77"
    for idx, fignum in enumerate(range(2, 9)):
        ax = axes.flat[idx]
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", color="#e4e9ed")
        ax.set_axisbelow(True)
        drawn = set()
        for (fig_no, curve), (x, y) in sorted(ref.items()):
            if fig_no != fignum:
                continue
            style = "o" if "circle" in curve else ("--" if "dashed" in curve else "-")
            if fignum == 4 and "circle" in curve:
                lbl = None if "Paper circles" in drawn else "Paper circles"
                drawn.add("Paper circles")
                ax.plot(x, y, "o", ms=6, mfc="white", mec=ink, mew=1.2, label=lbl)
            elif fignum == 4:
                ax.plot(x, y, "--", color=ink, lw=1.3, label="Paper empirical")
            else:
                lbl = None if "Paper vector" in drawn else "Paper vector"
                drawn.add("Paper vector")
                ax.plot(x, y, style, color=ink, lw=1.4, label=lbl)
        for (fig_no, curve), pts in sorted(grouped.items()):
            if fig_no != fignum:
                continue
            arr = np.array([(p[0], p[1]) for p in pts])
            kind = pts[0][2]
            color = blue if kind == "ideal" else red
            ls = "--" if kind == "ideal" else ":"
            label = "Eq. (18) ideal" if kind == "ideal" else "Eqs. (20)–(23)"
            if label not in drawn:
                ax.plot(arr[:, 0], arr[:, 1], ls, color=color, lw=1.4, label=label)
                drawn.add(label)
            else:
                ax.plot(arr[:, 0], arr[:, 1], ls, color=color, lw=1.4)
        ax.set_title(f"Fig. {fignum}", fontsize=11)
        if fignum == 4:
            ax.set_xlabel(r"$\bar{g}/\kappa$")
            ax.set_ylabel(r"$P_{\mathrm{spon}}$")
            ax.set_xlim(0.8, 6.3)
        else:
            ax.set_xlabel(r"$\kappa t$")
        ax.legend(loc="upper right", frameon=False, fontsize=7.5)
    ax = axes.flat[-1]
    ax.spines[["right", "top"]].set_visible(False)
    with path.with_name("comparison.csv").open() as f:
        scal = [r for r in csv.DictReader(f) if r["metric"].startswith("text_fig")]
    names = [r["metric"].replace("text_", "").replace("_P_", "\nP_") for r in scal]
    y_pos = np.arange(len(scal))
    paper_v = [float(r["paper"]) for r in scal]
    comp_v = [float(r["computed"]) for r in scal]
    ax.barh(y_pos+0.18, paper_v, height=0.34, color=ink, label="Paper")
    ax.barh(y_pos-0.18, comp_v, height=0.34, color=red, label="This work")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=6.5)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_title("Text noise probabilities", fontsize=11)
    ax.legend(loc="lower right", frameon=False, fontsize=8)
    fig.savefig(path.with_name("comparison.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="quant-ph/0208051 source tarball; otherwise use archived reference.csv")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.source)
    if args.plot:
        plot(args.output)
