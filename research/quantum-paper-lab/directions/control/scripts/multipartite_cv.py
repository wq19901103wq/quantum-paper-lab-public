"""van Loock & Braunstein, PRL 84, 3482 (2000): CV multipartite teleportation network."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import tarfile

import numpy as np
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT/"results/multipartite-cv-20261219"
REFERENCE = BASE/"reference.csv"
SOURCE_SHA = "d25e2c9534dc5ef5c03e8dfcbe855a8af2bbaa11a562ef626fb805eca520f103"
NS = (2, 3, 4, 8, 20, 50)
X0, X1 = 58.0536, 390.398
# Y-axis calibration from the EPS tick marks (not the frame edge).
FIG_AXES = {
    1: (77.971, 352.566, 0.40, 1.00),
    2: (84.487, 315.315, 0.45, 0.70),
}
FIG2_X0 = 67.236


def fidelity_n(N, r):
    """Eq. (fidelity): N equally squeezed single-mode states."""
    r = np.asarray(r, dtype=float)
    return (1 + np.exp(-2*r))**-0.5 * (1 + N/(2*np.exp(2*r) + (N-2)*np.exp(-2*r)))**-0.5


def fidelity_one(N, r):
    """One squeezed state of squeezing r_1 and N-1 vacua."""
    r = np.asarray(r, dtype=float)
    return (2 + 2*N/(N - 2 + 2*np.exp(2*r)))**-0.5


def optimal_gain(N, r):
    return (math.exp(4*r) - 1)/(math.exp(4*r) + (N-2)/2)


def optimal_gain_one(N, r):
    return (math.exp(2*r) - 1)/(math.exp(2*r) + (N-2)/2)


def momentum_variance(N, r, g):
    """Eq. (corr3): variance of p_k + p_l + g * sum_{j != k,l} p_j."""
    return (2 + (N-2)*g)**2/(4*N)*math.exp(-2*r) + (g-1)**2*(N-2)/(2*N)*math.exp(2*r)


def db_to_r(db):
    return db * math.log(10) / 20.0


def r_to_db(r):
    return r * 20.0 / math.log(10)


def write_table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def extract_reference(archive):
    """Extract the 12 Mathematica EPS polylines from quant-ph/9906021v2."""
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError("Expected the quant-ph/9906021v2 source archive")
    rows = []
    with tarfile.open(archive, "r:gz") as tar:
        for fig in (1, 2):
            eps = tar.extractfile(f"fig{fig}.eps").read().decode("latin1")
            x0 = FIG2_X0 if fig == 2 else X0
            y0, y1, f0, f1 = FIG_AXES[fig]
            segs = []
            for chunk in eps.split("S\n"):
                pts = re.findall(r"^([\d.]+) ([\d.]+) [mL]$", chunk, re.M)
                if len(pts) >= 15:
                    segs.append(np.array(pts, dtype=float))
            # First segment with >=15 points is the dashed classical F=0.5 line.
            for seg_idx, arr in enumerate(segs[1:], start=1):
                db = (arr[:, 0] - x0)/(X1 - x0)*20.0
                r = db_to_r(db)
                y = f0 + (arr[:, 1] - y0)/(y1 - y0)*(f1 - f0)
                best_N = min(NS, key=lambda N: float(np.max(np.abs(
                    (fidelity_n if fig == 1 else fidelity_one)(N, r) - y))))
                for d, ri, yi in zip(db, r, y):
                    rows.append(dict(figure=fig, N=best_N, seg=seg_idx,
                                     squeezing_db=d, r=ri, paper_F=yi))
    return rows


def load_reference():
    with REFERENCE.open() as f:
        return [dict(r, figure=int(r["figure"]), N=int(r["N"]), seg=int(r["seg"]),
                     squeezing_db=float(r["squeezing_db"]), r=float(r["r"]),
                     paper_F=float(r["paper_F"])) for r in csv.DictReader(f)]


def extrema(N):
    """Locate interior local maximum and minimum of F_opt(r) for N parties."""
    r = np.linspace(1e-5, 6.0, 60001)
    y = fidelity_n(N, r)
    lo_max = [(float(r[i]), float(y[i])) for i in range(1, len(r)-1)
              if y[i] > y[i-1] and y[i] > y[i+1]]
    lo_min = [(float(r[i]), float(y[i])) for i in range(1, len(r)-1)
              if y[i] < y[i-1] and y[i] < y[i+1]]
    return lo_max, lo_min


def run(output, source=None):
    output.parent.mkdir(parents=True, exist_ok=True)
    if source:
        ref = extract_reference(source)
        write_table(output.with_name("reference.csv"), ref)
    else:
        ref = load_reference()
    curve_rows = []
    curve_stats = []
    for fig in (1, 2):
        for N in NS:
            sub = [r for r in ref if r["figure"] == fig and r["N"] == N]
            fn = fidelity_n if fig == 1 else fidelity_one
            errs = []
            for row in sub:
                calc = float(fn(N, row["r"]))
                delta = calc - row["paper_F"]
                errs.append(abs(delta))
                curve_rows.append(dict(figure=fig, N=N, squeezing_db=row["squeezing_db"],
                                       r=row["r"], paper_F=row["paper_F"],
                                       computed_F=calc, delta=delta))
            curve_stats.append(dict(figure=fig, N=N, n_points=len(sub),
                                    max_abs=max(errs), rmse=float(np.sqrt(np.mean(np.square(errs))))))
    write_table(output.with_name("curves.csv"), curve_rows)

    checks = []
    # Analytical limits and optimal gains.
    for N in NS:
        checks.append((f"fig1_N{N}_at_zero", 0.5, float(fidelity_n(N, 0.0)), 1e-12))
        checks.append((f"fig1_N{N}_at_inf", 1.0, float(fidelity_n(N, 50.0)), 1e-12))
        checks.append((f"fig2_N{N}_at_zero", 0.5, float(fidelity_one(N, 0.0)), 1e-12))
        checks.append((f"fig2_N{N}_at_inf", 1/math.sqrt(2), float(fidelity_one(N, 50.0)), 1e-12))
    # Bipartite two-mode limit with two squeezed states: F = 1/(1 + exp(-2r)).
    checks.append(("bipartite_two_squeezed_inf", 1.0, float(fidelity_n(2, 50.0)), 1e-12))
    checks.append(("bipartite_one_squeezed_inf", 1/math.sqrt(2), float(fidelity_one(2, 50.0)), 1e-12))
    # Tripartite r=0 and r->inf gains.
    checks.append(("gain3_zero", 0.0, optimal_gain(3, 0.0), 1e-12))
    checks.append(("gain3_inf", 1.0, optimal_gain(3, 50.0), 1e-12))

    scalar_rows = []
    for name, paper, comp, tol in checks:
        scalar_rows.append(dict(category="limit", metric=name, paper=paper, computed=comp,
                                delta=comp-paper, tolerance=tol, passed=abs(comp-paper) <= tol))

    # Extrema behavior around N=27 and N=30.
    extrema_info = {}
    for N in (26, 27, 29, 30, 50):
        mx, mn = extrema(N)
        extrema_info[str(N)] = dict(local_max=mx, local_min=mn)
        if N == 26:
            ok = not mx and not mn
            scalar_rows.append(dict(category="extrema", metric="N26_monotonic", paper=0.0,
                                    computed=float(bool(mx or mn)), delta=float(bool(mx or mn)),
                                    tolerance=0.0, passed=ok))
        else:
            ok = len(mx) == 1 and len(mn) == 1
            min_val = mn[0][1] if mn else float("nan")
            scalar_rows.append(dict(category="extrema", metric=f"N{N}_min_F", paper=0.5,
                                    computed=min_val, delta=min_val-0.5, tolerance=0.005,
                                    passed=ok and (min_val > 0.5 if N < 30 else min_val < 0.5)))

    # Optimal gain minimizes the momentum variance Eq. (corr3).
    for N in (3, 4, 8, 20, 50):
        for r in (0.1, 0.5, 1.0, 2.0):
            g_opt = optimal_gain(N, r)
            g_num = brentq(lambda g: (2 + (N-2)*g)*(N-2)/(2*N)*math.exp(-2*r)
                           + 2*(g-1)*(N-2)/(2*N)*math.exp(2*r), 0.0, 2.0)
            scalar_rows.append(dict(category="gain", metric=f"gain_N{N}_r{r}", paper=g_num,
                                    computed=g_opt, delta=g_opt-g_num, tolerance=1e-10,
                                    passed=abs(g_opt-g_num) <= 1e-10))

    write_table(output.with_name("comparison.csv"), scalar_rows)
    all_curves_ok = all(s["max_abs"] < 2e-5 for s in curve_stats)
    result = dict(
        paper_id="doi:10.1103/PhysRevLett.84.3482",
        curve_stats=curve_stats,
        all_curves_within_2em5=all_curves_ok,
        scalar_checks=scalar_rows,
        extrema=extrema_info,
        paper_reproduced=all_curves_ok and all(r["passed"] for r in scalar_rows),
    )
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    with path.with_name("curves.csv").open() as f:
        rows = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.15), layout="constrained")
    colors = ["#202f42", "#b93d22", "#107e77", "#5b6abf", "#a06800", "#7b3f8c"]
    for ax, fignum, title in ((axes[0], 1, "N squeezed states (Fig. 1)"),
                              (axes[1], 2, "One squeezed state (Fig. 2)")):
        for color, N in zip(colors, NS):
            sub = [r for r in rows if int(r["figure"]) == fignum and int(r["N"]) == N]
            x = [float(r["squeezing_db"]) for r in sub]
            yp = [float(r["paper_F"]) for r in sub]
            yc = [float(r["computed_F"]) for r in sub]
            ax.plot(x, yp, ".", color=color, ms=4, alpha=0.7)
            ax.plot(x, yc, "-", color=color, lw=1.3, label=f"N={N}")
        ax.axhline(0.5, ls="--", color="#666666", lw=1.0)
        ax.set_xlabel("Squeezing [dB]")
        ax.set_ylabel("Optimized fidelity F")
        ax.set_title(title, fontsize=11)
        ax.legend(frameon=False, fontsize=8.5, loc="upper left" if fignum == 1 else "lower right")
        ax.spines[["right", "top"]].set_visible(False)
    fig.savefig(path.with_name("comparison.png"), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="quant-ph/9906021v2 tarball; otherwise use archived reference.csv")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.source)
    if args.plot:
        plot(args.output)
