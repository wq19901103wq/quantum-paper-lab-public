"""Adesso & Illuminati, PRL 95, 150503 (2005): optimal CV teleportation fidelity."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tarfile

import numpy as np
from scipy.optimize import minimize, minimize_scalar

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/adesso-optimal-teleportation-20261219"
REFERENCE = BASE / "reference.csv"
NS = (2, 3, 4, 8, 20, 50)
# PScript_WinNT_Incr integer coordinates in finopt.eps, calibrated from tick marks.
MAIN_X0, MAIN_X20 = 952.0, 3237.0
MAIN_Y05, MAIN_Y10 = 2030.0, 588.0
INSET_X49, INSET_X51 = 2405.0, 3231.0
INSET_Y072, INSET_Y073 = 1927.0, 1403.0
SOURCE_SHA = "72d71b53c8bf193363f27c2d2abfcc79f4fca3c0092aed98990da5a044a7a0f5"


def db_to_r(db):
    return db * math.log(10) / 20.0


def r_to_db(r):
    return r * 20.0 / math.log(10)


def eta_n(N, r, n1=1.0, n2=1.0):
    """Eq. (fidn): generalized symplectic eigenvalue of the localized pair."""
    r = np.asarray(r, dtype=float)
    return np.sqrt(N * n1 * n2 / (2.0 * np.exp(4.0 * r) + (N - 2.0) * n1 / n2))


def fidelity_opt(N, r, n1=1.0, n2=1.0):
    """Eq. (fiopt2) / Eq. (fidn): optimal coherent-state teleportation fidelity."""
    return 1.0 / (1.0 + eta_n(N, r, n1, n2))


def phi_2(r_bar, d, n1=1.0, n2=1.0):
    """Eq. (fidd): quadrature-noise product for the two-user protocol."""
    return np.exp(-4.0 * r_bar) * (np.exp(2.0 * (r_bar + d)) + n1) * (np.exp(2.0 * (r_bar - d)) + n2)


def d_opt_2(n1=1.0, n2=1.0):
    """Optimal squeezing asymmetry d = (r1 - r2)/2 for N = 2."""
    return 0.25 * math.log(n1 / n2)


def g_opt_n(N, r_bar, n1=1.0, n2=1.0):
    """Eq. (gopt): optimal classical gain for the N-user network."""
    return 1.0 - N / ((N - 2.0) + 2.0 * np.exp(4.0 * r_bar) * n2 / n1)


def d_opt_n(N, r_bar, n1=1.0, n2=1.0):
    """Eq. (dopt): optimal resource asymmetry for the N-user network."""
    return r_bar + 0.25 * np.log(N / ((N - 2.0) + 2.0 * np.exp(4.0 * r_bar) * n2 / n1))


def p_tot_variance(N, r_bar, d, g, n1=1.0, n2=1.0):
    """Eq. (avrel): variance of p_k + p_l + g sum_{j!=k,l} p_j."""
    return ((2.0 + (N - 2.0) * g) ** 2 * n1 * np.exp(-2.0 * (r_bar + d))
            + 2.0 * (g - 1.0) ** 2 * (N - 2.0) * n2 * np.exp(2.0 * (r_bar - d))) / 4.0


def fidelity_equal_squeezers(N, r):
    """Resource built from N equally squeezed single-mode states (van Loock & Braunstein)."""
    r = np.asarray(r, dtype=float)
    return (1.0 + np.exp(-2.0 * r)) ** -0.5 * (1.0 + N / (2.0 * np.exp(2.0 * r) + (N - 2.0) * np.exp(-2.0 * r))) ** -0.5


def entropy_f(x):
    """f(x) = (1+x)^2/(4x) log[(1+x)^2/(4x)] - (1-x)^2/(4x) log[(1-x)^2/(4x)]."""
    if x <= 0.0:
        return 0.0
    u = (1.0 + x) ** 2 / (4.0 * x)
    v = (1.0 - x) ** 2 / (4.0 * x)
    return u * math.log(u) - (v * math.log(v) if v else 0.0)


def entanglement_of_formation_symmetric(eta):
    return max(0.0, entropy_f(eta))


def entanglement_of_teleportation(N, r, n1=1.0, n2=1.0):
    """Eq. (et): E_T = max{0, (1 - eta_N)/(1 + eta_N)}."""
    e = eta_n(N, r, n1, n2)
    return max(0.0, float((1.0 - e) / (1.0 + e))) if np.ndim(e) == 0 else np.maximum(0.0, (1.0 - e) / (1.0 + e))


def contangle_from_et(et):
    """Residual CV tangle E_tau as a function of E_T (three-mode pure symmetric states)."""
    if et <= 0.0:
        return 0.0
    if et >= 1.0 - 1e-15:
        return float("inf")
    a = 2.0 * math.sqrt(2.0) * et - (et + 1.0) * math.sqrt(et * et + 1.0)
    b = (et - 1.0) * math.sqrt(et * (et + 4.0) + 1.0)
    c = (et * et + 1.0) / (et * (et + 4.0) + 1.0)
    return math.log(a / b) ** 2 - 0.5 * math.log(c) ** 2


def parse_eps(tar_path):
    with tarfile.open(tar_path) as tf:
        txt = tf.extractfile("finopt.eps").read().decode("latin1")
    blocks = re.findall(r"N (\d+) (\d+) M ((?:\d+ \d+ I\s*)+)K", txt)
    long_curves = []
    for x0, y0, rest in blocks:
        pts = [(int(x0), int(y0))] + [(int(a), int(b)) for a, b in re.findall(r"(\d+) (\d+) I", rest)]
        if len(pts) >= 20:
            long_curves.append(pts)
    if len(long_curves) < 7:
        raise ValueError("Expected 6 main curves and 1 inset solid curve in finopt.eps")
    segs = re.findall(r"N (\d+) (\d+) M (\d+) (\d+) I", txt)
    dash_pts = []
    for x0, y0, x1, y1 in segs:
        x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
        if 2384 <= x0 <= 3252 and 1388 <= y0 <= 1926 and 2384 <= x1 <= 3252 and 1388 <= y1 <= 1926:
            dash_pts.extend([(x0, y0), (x1, y1)])
    return long_curves[:6], long_curves[6], sorted(set(dash_pts))


def load_reference(source=None):
    if source:
        main, inset, dash = parse_eps(source)
        REFERENCE.parent.mkdir(parents=True, exist_ok=True)
        with REFERENCE.open("w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["panel", "curve", "px", "py"])
            for i, pts in enumerate(main):
                for px, py in pts:
                    wr.writerow(["main", f"N={NS[i]}", px, py])
            for px, py in inset:
                wr.writerow(["inset", "N=3_optimal", px, py])
            for px, py in dash:
                wr.writerow(["inset", "N=3_dashed_dotted", px, py])
    with REFERENCE.open() as f:
        rows = list(csv.DictReader(f))
    main = [[] for _ in NS]
    inset, dash = [], []
    for r in rows:
        pt = (int(r["px"]), int(r["py"]))
        if r["panel"] == "main":
            main[NS.index(int(r["curve"].split("=")[1]))].append(pt)
        elif r["curve"] == "N=3_optimal":
            inset.append(pt)
        else:
            dash.append(pt)
    return main, inset, dash


def run(output, source=None, plot=False):
    main_curves, inset_opt, inset_dash = load_reference(source)
    curve_stats = []
    comp_rows = []
    for N, pts in zip(NS, main_curves):
        diffs = []
        for px, py in pts:
            db = (px - MAIN_X0) / (MAIN_X20 - MAIN_X0) * 20.0
            val = 0.5 + (MAIN_Y05 - py) / (MAIN_Y05 - MAIN_Y10) * 0.5
            calc = float(fidelity_opt(N, db_to_r(db)))
            diffs.append(calc - val)
            comp_rows.append(dict(panel="main", N=N, db=db, paper=val, computed=calc, diff=calc - val))
        curve_stats.append(dict(panel="main", N=N, points=len(pts), max_abs=float(np.max(np.abs(diffs))),
                                rmse=float(np.sqrt(np.mean(np.square(diffs))))))
    inset_diffs = []
    for px, py in inset_opt:
        db = 4.9 + (px - INSET_X49) / (INSET_X51 - INSET_X49) * 0.2
        val = 0.72 + (INSET_Y072 - py) / (INSET_Y072 - INSET_Y073) * 0.01
        calc = float(fidelity_opt(3, db_to_r(db)))
        inset_diffs.append(calc - val)
        comp_rows.append(dict(panel="inset_opt", N=3, db=db, paper=val, computed=calc, diff=calc - val))
    curve_stats.append(dict(panel="inset_opt", N=3, points=len(inset_opt), max_abs=float(np.max(np.abs(inset_diffs))),
                            rmse=float(np.sqrt(np.mean(np.square(inset_diffs))))))
    dash_diffs = []
    for px, py in inset_dash:
        db = 4.9 + (px - INSET_X49) / (INSET_X51 - INSET_X49) * 0.2
        val = 0.72 + (INSET_Y072 - py) / (INSET_Y072 - INSET_Y073) * 0.01
        calc = float(fidelity_equal_squeezers(3, db_to_r(db)))
        dash_diffs.append(calc - val)
    curve_stats.append(dict(panel="inset_dashed_dotted_vs_equal", N=3, points=len(inset_dash),
                            max_abs=float(np.max(np.abs(dash_diffs))),
                            rmse=float(np.sqrt(np.mean(np.square(dash_diffs))))))

    # Algebraic checks: d_opt and g_opt must match numerical minimization of phi.
    r_grid = np.linspace(0.0, 3.0, 301)
    r_test = 0.8
    d_num = minimize_scalar(lambda d: phi_2(r_test, d, 2.0, 0.5), bounds=(-r_test, r_test), method="bounded").x
    d_err_2 = abs(d_num - d_opt_2(2.0, 0.5))
    g_num = minimize_scalar(lambda g: p_tot_variance(8, r_test, 0.0, g, 2.0, 0.5), bounds=(-1.0, 2.0), method="bounded").x
    gn_err = abs(g_num - g_opt_n(8, r_test, 2.0, 0.5))
    # N=2 reduces to the two-user optimal fidelity: eta_2 = sqrt(n1 n2) exp(-2 r_bar).
    n2_err = max(abs(float(eta_n(2, r, 2.0, 0.5)) - math.sqrt(1.0) * math.exp(-2.0 * r))
                 for r in r_grid)
    fid_identity_err = float(n2_err)

    # E_F = f(1/F_opt - 1) and E_F^{loc} = f((1-E_T)/(1+E_T)); for N=2 they equal E_F.
    ef_err = max(abs(entanglement_of_formation_symmetric(float(1.0 / fidelity_opt(2, r) - 1.0))
                     - entropy_f(float((1.0 - entanglement_of_teleportation(2, r)) / (1.0 + entanglement_of_teleportation(2, r)))))
                 for r in r_grid)
    # Pure-state N=3: optimal preparation stays nonclassical for any r > 0; equal squeezers dip below 0.5 for N >= 30.
    opt_min_n3 = float(np.min(fidelity_opt(3, np.linspace(1e-6, 5.0, 5000))))
    eq_min_n30 = float(np.min(fidelity_equal_squeezers(30, np.linspace(0.0, 5.0, 5000))))
    eq_opt_gap = float(np.min(fidelity_opt(3, r_grid) - fidelity_equal_squeezers(3, r_grid)))

    main_curves_ok = all(s["max_abs"] < 0.0035 for s in curve_stats if s["panel"] == "main")
    inset_optimal_ok = next(s["max_abs"] < 0.0035 for s in curve_stats if s["panel"] == "inset_opt")
    # The EPS extraction contains only one of the inset's two non-optimal resources.
    # Keep the local comparisons visible, but do not claim the complete figure.
    inset_nonoptimal_complete = False
    passed = (main_curves_ok and inset_optimal_ok and inset_nonoptimal_complete
              and d_err_2 < 1e-7 and gn_err < 1e-7 and fid_identity_err < 1e-12
              and ef_err < 1e-12 and opt_min_n3 > 0.5 and eq_min_n30 < 0.5)
    metrics = dict(
        paper_reproduced=bool(passed),
        main_curves_reproduced=bool(main_curves_ok),
        inset_optimal_reproduced=bool(inset_optimal_ok),
        inset_nonoptimal_resources_compared=inset_nonoptimal_complete,
        curve_stats=curve_stats,
        optimization_checks=dict(d_opt_2_err=float(d_err_2), g_opt_n_err=float(gn_err),
                                 eta_2_reduction_err=float(fid_identity_err)),
        entropy_identity_max_err=float(ef_err),
        n3_opt_min_fidelity=opt_min_n3,
        n30_equal_min_fidelity=eq_min_n30,
        n3_opt_minus_equal_min=float(eq_opt_gap),
        contangle_sample=dict(ET_0=contangle_from_et(0.0), ET_0_5=contangle_from_et(0.5), ET_0_8=contangle_from_et(0.8)),
        note="PScript EPS uses integer coordinates (~0.00035 F per unit on main plot, ~0.00002 on inset).",
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False))
    with output.with_name("comparison.csv").open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["panel", "N", "db", "paper", "computed", "diff"], lineterminator="\n")
        wr.writeheader()
        wr.writerows(comp_rows)
    if plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
        dbs = np.linspace(0, 20, 300)
        for N in NS:
            pts = main_curves[NS.index(N)]
            ex = [(p[0] - MAIN_X0) / (MAIN_X20 - MAIN_X0) * 20.0 for p in pts]
            ey = [0.5 + (MAIN_Y05 - p[1]) / (MAIN_Y05 - MAIN_Y10) * 0.5 for p in pts]
            axes[0].plot(ex, ey, "o", ms=3, alpha=0.6)
            axes[0].plot(dbs, fidelity_opt(N, db_to_r(dbs)), lw=1.2, label=f"N={N}")
        axes[0].set(xlabel="Average squeezing (dB)", ylabel="Optimal fidelity", title="Adesso & Illuminati Fig. 1: N-user networks")
        axes[0].legend(fontsize=8)
        idb = np.linspace(4.9, 5.1, 100)
        ix = [4.9 + (p[0] - INSET_X49) / (INSET_X51 - INSET_X49) * 0.2 for p in inset_opt]
        iy = [0.72 + (INSET_Y072 - p[1]) / (INSET_Y072 - INSET_Y073) * 0.01 for p in inset_opt]
        axes[1].plot(ix, iy, "ko", ms=4, label="EPS solid (optimal)")
        axes[1].plot(idb, fidelity_opt(3, db_to_r(idb)), "b-", lw=1.4, label="Optimal Eq. (fidn)")
        axes[1].plot(idb, fidelity_equal_squeezers(3, db_to_r(idb)), "r--", lw=1.2, label="Equal squeezers")
        axes[1].set(xlabel="Average squeezing (dB)", ylabel="Fidelity", title="Inset: N=3 comparison")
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
