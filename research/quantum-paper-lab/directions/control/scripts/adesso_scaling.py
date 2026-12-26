"""Read both figures of quant-ph/0406053v2 and test the multipartite scaling laws."""
import argparse
import csv
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import numpy as np

from adesso_multipartite_cv_entanglement import (
    direct_log_negativity, ghz_block_params, ghz_covariance, localized_log_negativity, sympl_eigs,
)

BASE = Path(__file__).resolve().parents[1] / "results/adesso-scaling-20261226"
MODES = (2, 3, 4, 5, 10, 50, 200, 1000, "inf")
COLORS = {"0 1 1": 8, "0 1 0": 1, "1 .5 0": 3, "1 0 0": 5, "1 0 1": 7, "0 0 1": 9}


def extract(source):
    eps = (source / "nghz.eps").read_text(encoding="latin1").split("% Scaling calculations\n")[1]
    x0, dx, y0, dy = map(float, eps.splitlines()[0].split()[:4])
    curves = []
    for color, k in COLORS.items():
        trace = eps.split(f"\n{color} r\n")[1].split("\ns\n")[0]
        for x, y in re.findall(r"^([\d.]+) ([\d.]+) [mL]$", trace, re.M):
            curves.append([k, round((float(x) - x0) / dx, 8), (float(y) - y0) / dy])
    if len(curves) != 256:
        raise ValueError("Expected all six EPS traces from v2")
    paths = [p for p in ET.parse(source / "f4.svg").iter() if p.get("d") and p.get("fill")]

    def points(i):
        path = paths[i]
        xy = np.array(re.findall(r"[ML] ([-.\d]+) ([-.\d]+)", path.get("d")), float)
        if path.get("transform") == "matrix(0.1, 0, 0, -0.1, 0, 792)":
            return xy
        if path.get("transform") is None and len(xy) == 5 and np.array_equal(xy[0], xy[4]):
            return xy * [10, -10] + [0, 7920]
        raise ValueError("Unexpected SVG coordinate frame")

    grid = []
    for i in range(1, 23, 2):
        ab, bc = points(i), points(i + 1)
        if not np.array_equal(ab[1], bc[0]):
            raise ValueError("Broken grid")
        grid.append([ab[0], ab[1], bc[1]])
    ticks = [points(i)[0] for i in range(27, 37)]
    bars = []
    for series, start in enumerate([85, 37]):
        for i in range(8):
            side, front = points(start + 6*i), points(start + 6*i + 2)
            if not np.array_equal(front[[3, 2]], side[:2]):
                raise ValueError("Disconnected faces")
            edges = [front[:2], side[:2], side[[3, 2]]]
            bars.append(dict(series=series, modes=MODES[i + series], edges=np.round(edges, 5).tolist()))
    return dict(curves=curves, grid=np.array(grid).tolist(), ticks=np.array(ticks).tolist(), bars=bars)


def project(p, x, y, z):
    uvw = p @ [x, y, z, 1]
    return uvw[:2] / uvw[2]


def calibrate(grid, ticks):
    # Homogeneous projection from the grid alone, with P[2,3] fixed at 1.
    xyz = np.array([[x, y, i/10, 1] for i in range(11) for x, y in [(0, 0), (0, 1), (1, 1)]])
    uv = np.reshape(grid, (-1, 2))
    design = np.column_stack([np.vstack([np.kron(np.eye(2), r) for r in xyz]),
                              -np.repeat(xyz[:, :3], 2, axis=0) * uv.reshape(-1, 1)])
    coef, _, rank, _ = np.linalg.lstsq(design, uv.ravel(), rcond=None)
    if rank != 11:
        raise ValueError("Insufficient independent grid lines")
    p = np.append(coef, 1).reshape(3, 4)
    grid_error = max(np.linalg.norm(project(p, *r[:3]) - pt) for r, pt in zip(xyz, uv))
    holdout = max(np.linalg.norm(project(p, i/9, 0, 0) - pt) for i, pt in enumerate(ticks))
    return p, float(grid_error), float(holdout)


def read_edge(p, base, top):
    x, y, w = np.linalg.solve(p[:, [0, 1, 3]], [*base, 1])
    # Each edge has its own footprint. Solve both projected coordinates for its height.
    a = p[:2, 2] - np.array(top) * p[2, 2]
    z = a @ (np.subtract(top, base) / w) / (a @ a)
    return x/w, y/w, z


def ghz_en(b, n, k):
    """N is the number of modes other than the first. Keep the same parent for each K."""
    if b < 1 or not 1 <= k <= n:
        raise ValueError("Require b >= 1 and 1 <= K <= N")
    if k == n:
        return math.acosh(b)
    t = b*b - 1
    det = 1 + (k + 1) * (n - k) * t / n
    delta_pt = 1 + det + 4*k*t/n
    return 0.5 * math.log((delta_pt + math.sqrt(delta_pt**2 - 4*det)) / (2*det))


def fig2_theory(modes, series, b=1.5):
    if modes == "inf":
        if series == 0:
            return 0.0
        delta_pt = 5*b*b - 3
        return 0.5 * math.log((delta_pt + math.sqrt(delta_pt**2 - 4*b*b)) / (2*b*b))
    return ghz_en(b, modes-1, modes-2 if series else 1)


def read_bars(data):
    p, ge, te = calibrate(data["grid"], data["ticks"])
    rows = []
    for bar in data["bars"]:
        modes, series = bar["modes"], bar["series"]
        coords = np.array([read_edge(p, *edge) for edge in bar["edges"]])
        index = MODES.index(modes)
        if not (np.all((coords[:, 0] * 9).astype(int) == index)
                and np.all((coords[:, 1] > 0.5) == bool(series))):
            raise ValueError("Bar in wrong group or series")
        h = coords[:, 2]
        theory = fig2_theory(modes, series)
        rows.append(dict(modes=modes, partition="1x(N-1)" if series else "1x1",
                         left=h[0], right=h[1], back=h[2], spread=np.ptp(h),
                         paper=h.mean(), computed=theory, difference=theory-h.mean()))
    return rows, ge, te


def purity_bounds(a, c, d):
    """Ref. [8]: a,c,d are inverse marginal and global purities of the equivalent pair."""
    def negativity(delta):
        pt = 2*(a*a+c*c) - delta
        return max(0.0, 0.5*math.log((pt + math.sqrt(max(0, pt*pt-4*d*d))) / (2*d*d)))

    return negativity(min(1+d*d, (a+c)**2-2*d)), negativity((a-c)**2+2*d)


def mixed_case(n, b, bath):
    eta = np.repeat([0.6] + [0.85]*n, 2)
    root = np.sqrt(eta)
    cm = ghz_covariance(b, n+1)*np.outer(root, root) + np.diag((1-eta)*bath)
    alpha, gamma, block = cm[:2, :2], cm[:2, 2:4], cm[2:, 2:]
    det = np.linalg.det
    pair = sympl_eigs(block[:4, :4])
    nu, plus = pair
    # Eq. (3) from the two-mode marginal, checked against the whole symmetric block.
    coll_sq = -n*(n-2)*det(block[:2, :2]) + (n-1)/2*(n*plus**2 + (n-2)*nu**2)
    block_error = max(abs(sympl_eigs(block) - np.sort([nu]*(n-1)+[math.sqrt(coll_sq)])))
    purity_error = abs(det(block)**(-0.5) - nu**(1-n)/math.sqrt(coll_sq))
    eq_det = det(cm)/nu**(2*n-2)
    eq_block = det(block)/nu**(2*n-2)

    def spectrum(sign):
        delta = det(alpha) + sign*2*n*det(gamma) + eq_block
        high = (delta + math.sqrt(delta**2-4*eq_det))/2
        low = math.sqrt(eq_det/high)
        return low, np.sort([nu]*(n-1) + [low, math.sqrt(high)])

    pt = cm.copy()
    pt[1, :] *= -1
    pt[:, 1] *= -1
    low, pt_eigs = spectrum(-1)
    en = max(0.0, -math.log(low))
    direct = direct_log_negativity(cm)
    lower, upper = purity_bounds(math.sqrt(det(alpha)), math.sqrt(eq_block), math.sqrt(eq_det))
    ev = sympl_eigs(cm)
    return dict(N=n, b=b, bath=bath, min_physical=ev[0], degenerate=nu, block_error=block_error,
                purity_error=purity_error, spectrum_error=max(abs(spectrum(1)[1]-ev)),
                pt_error=max(abs(pt_eigs-sympl_eigs(pt))), direct=direct, equivalent=en,
                en_error=abs(en-direct), lower=lower, upper=upper, width=upper-lower)


def write_rows(out, name, rows):
    with (out / (name + ".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def plot_results(out, curves, bars):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
    colors = ["#275381", "#099381", "#b16d25", "#b34847", "#824795", "#27324a"]
    for k, color in zip(sorted(COLORS.values()), colors):
        pts = [r for r in curves if r["K"] == k]
        b = np.linspace(1, 8, 800)
        left.plot(b, [ghz_en(x, 9, k) for x in b], color=color, lw=1.4, label=f"K = {k}")
        left.scatter([r["b"] for r in pts], [r["paper"] for r in pts],
                     edgecolors=color, facecolors="none", s=15)
    left.set(xlabel="Local variance b", title="Fig. 1    Ten-mode parent", xlim=(0.92, 8.1))
    left.legend(ncol=2, frameon=False, loc="upper left", fontsize=9)
    for s, color in enumerate([colors[0], colors[3]]):
        pts = bars[8*s:8*s+8]
        x = np.arange(8)+s
        right.plot(x, [r["computed"] for r in pts], "-", lw=1.5, color=color, label=pts[0]["partition"])
        right.scatter(x, [r["paper"] for r in pts], s=38, edgecolors=color, facecolors="none")
    right.scatter(8, 0, marker="x", color=colors[0], label="Zero limit (no height)")
    right.set_xticks(range(9), [*MODES[:-1], "∞"])
    right.set(xlabel="Total modes N + 1 (categories)", title="Fig. 2    Fixed b = 1.5", ylim=(-.04, 1.03))
    right.legend(frameon=False, fontsize=9)
    for ax in (left, right):
        ax.set_ylabel("Logarithmic negativity (nat)")
        ax.grid(axis="y", alpha=.2)
        ax.spines[["right", "top"]].set_visible(False)
    fig.suptitle("GHZ entanglement     /     lines: calculation     circles: original figure", fontsize=13)
    fig.savefig(out / "scaling.png", dpi=160)
    plt.close(fig)


def run(output, source=None, plot=False):
    out = output.parent
    out.mkdir(exist_ok=True, parents=True)
    if source:
        data = extract(source)
        (out / "geometry.json").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    else:
        data = json.loads((BASE / "geometry.json").read_text())
    bars, ge, te = read_bars(data)
    curves = [dict(K=k, b=b, paper=y, computed=ghz_en(b, 9, k), difference=ghz_en(b, 9, k)-y)
              for k, b, y in data["curves"]]
    checks = []
    for b in sorted({r["b"] for r in curves}):
        cm = ghz_covariance(b, 10)
        eps = ghz_block_params(b, 10)
        for k in range(1, 10):
            direct = direct_log_negativity(cm[:2*k+2, :2*k+2])
            localized = localized_log_negativity(b, *eps, k)
            en = ghz_en(b, 9, k)
            checks.append(dict(b=b, K=k, direct=direct, localized=localized, computed=en,
                               max_error=max(abs(en-direct), abs(localized-direct), abs(localized-en))))
    mixed = [mixed_case(n, b, bath) for n in (2, 3, 5, 9) for b in (1.5, 3) for bath in (1, 1.2)]
    limits = []
    for n in range(2, 21):
        for k in range(1, n):
            exact = -0.5 * math.log1p(-4*k / (n*(k+1)-k*(k-3)))
            value = ghz_en(1e6, n, k)
            limits.append(dict(N=n, K=k, limit=exact, computed=value, difference=value-exact))
    for name, rows in [("fig1", curves), ("fig2", bars), ("hierarchy", checks),
                       ("mixed", mixed), ("limits", limits)]:
        write_rows(out, name, rows)
    en = np.reshape([r["computed"] for r in checks], (-1, 9))
    dark = [r["computed"] for r in bars[:8]] + [fig2_theory("inf", 0)]
    light = [r["computed"] for r in bars[8:]]
    errors = {key: float(max(r[key] for r in mixed)) for key in mixed[0] if key.endswith("_error")}

    def summary(rows, tol):
        d = [abs(r["difference"]) for r in rows]
        return dict(points=len(d), tolerance=tol, passed=sum(bool(x <= tol) for x in d), max_abs=float(max(d)))

    metrics = dict(
        fig1=summary(curves, .0101), fig2=summary(bars, .005), grid_error=ge, holdout_error=te,
        max_height_spread=float(max(r["spread"] for r in bars)),
        hierarchy_points=len(checks), max_pure_error=max(r["max_error"] for r in checks),
        vacuum_max=float(max(abs(en[0]))), min_positive=float(en[1:].min()),
        min_step=float(np.diff(en[1:], axis=1).min()),
        full_error=max(abs(r["direct"]-math.acosh(r["b"])) for r in checks if r["K"] == 9),
        full_size_error=max(abs(direct_log_negativity(ghz_covariance(1.5, m))-math.acosh(1.5))
                            for m in range(2, 13)),
        purity_covered=sum(bool(r["lower"]-1e-9 <= r["direct"] <= r["upper"]+1e-9) for r in mixed),
        widest_interval=max(r["width"] for r in mixed),
        mixed_points=len(mixed), min_physical=float(min(r["min_physical"] for r in mixed)), mixed_errors=errors,
        dark_decreases=bool(np.all(np.diff(dark) < 0)), light_increases=bool(np.all(np.diff(light) > 0)),
        same_at_three=dark[1] == light[0], infinite_modes=[dark[-1], light[-1]],
        squeezing=summary(limits, 1e-9), max_limit=max(r["limit"] for r in limits), bound=math.log(5)/2)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    if plot:
        plot_results(out, curves, bars)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, help="Directory containing nghz.eps and f4.svg")
    parser.add_argument("--output", type=Path, default=BASE / "metrics.json")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.output, args.source, args.plot), indent=2))
