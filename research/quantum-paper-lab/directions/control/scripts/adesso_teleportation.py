"""quant-ph/0412125v4. Compare the N-splitter, printed formulas and nine EPS paths."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

import numpy as np
from decimal import Decimal, localcontext
from scipy.optimize import brentq

import adesso_optimal_teleportation as old

BASE = Path(__file__).resolve().parents[1] / "results/adesso-teleportation-20261226"
TICKS = {
    "main": ([952, 1525, 2097, 2664, 3237], [2030, 1738, 1452, 1166, 874, 588], (0, 20), (.5, 1)),
    "inset": ([2405, 2610, 2815, 3026, 3231], [1868, 1776, 1684, 1592, 1495, 1403], (4.9, 5.1), (.72, .73))
}


def read_eps(path):
    text = path.read_text(encoding="latin1")
    # Short segments are stored in drawing order on opposite sides of the solid inset polyline.
    traces = list(re.finditer(r"N (\d+ \d+) M ((?:\d+ \d+ I\s*){19,})K", text))
    if len(traces) != 7:
        raise ValueError("Expected six main curves and one solid inset path")
    groups = []
    for match in traces:
        xy = [match[1]] + re.findall(r"(\d+ \d+) I", match[2])
        groups.append([tuple(map(int, pt.split())) for pt in xy])
    frame = text.index("N 3253 1927 M 3253 1387 I K") + len("N 3253 1927 M 3253 1387 I K")
    for start, end, count in [(frame, traces[-1].start(), 36), (traces[-1].end(), len(text), 41)]:
        segments = re.findall(r"N (\d+) (\d+) M (\d+) (\d+) I K", text[start:end])
        if len(segments) != count:
            raise ValueError("Check inset path order and frame")
        points = [(int(s[i]), int(s[i+1])) for s in segments for i in (0, 2)]
        groups.append(list(dict.fromkeys(points)))
    return [dict(panel="main" if i < 6 else "inset", N=old.NS[i] if i < 6 else 3,
                 resource="optimal" if i < 7 else ("unbiased" if i == 7 else "equal"), x=x, y=y)
            for i, pts in enumerate(groups) for x, y in pts]


def axis_map(ticks, limits, fit):
    values = np.linspace(*limits, len(ticks))
    if fit:
        return np.polyfit(values, ticks, 1)
    slope = (ticks[-1]-ticks[0])/(values[-1]-values[0])
    return slope, ticks[0]-slope*values[0]


def offset(n, r, resource):
    if resource == "optimal":
        return float(old.d_opt_n(n, r))
    if resource == "equal":
        return 0.0
    if resource != "unbiased" or n != 3:
        raise ValueError("Expected the three-mode Bowen preparation")
    u = math.exp(4*r)
    return math.log((1+2*u)/(u+2))/4


def splitter(n):
    # Each neighboring pair implements B_{j,j+1}(arccos(1/sqrt(N-j))).
    u = np.eye(n)
    for j in range(n-1):
        c = 1/math.sqrt(n-j)
        s = math.sqrt(1-c*c)
        u[j:j+2] = np.array([[c, s], [s, -c]]) @ u[j:j+2]
    return u


def covariance(n, r, d, n1=1., n2=1.):
    u = splitter(n)
    r1, r2 = r+d, r-d
    def quad(sign):
        var = [n1*math.exp(sign*2*r1)] + [n2*math.exp(-sign*2*r2)]*(n-1)
        return (u * var) @ u.T
    return quad(1), quad(-1)


def noise(x, p, g):
    vx = x[0, 0] + x[1, 1] - 2*x[0, 1]
    weight = np.array([1., 1.] + [g]*(len(x)-2))
    return vx, weight @ p @ weight


def fidelity(vx, vp):
    return 2 / math.sqrt((2+vx)*(2+vp))


def theory(n, r, resource):
    # This is also cheap for the horizontal error interval. Check against the full splitter below.
    d = offset(n, r, resource)
    vx = 2*math.exp(-2*(r-d))
    vp = 2*math.exp(2*(r-d))*n/((n-2)+2*math.exp(4*r))
    return fidelity(vx, vp)


def compare(row, fit=False):
    panel, n, kind = row["panel"], int(row["N"]), row["resource"]
    xt, yt, xr, yr = TICKS[panel]
    sx, x0 = axis_map(xt, xr, fit)
    sy, y0 = axis_map(yt, yr, fit)
    db = (int(row["x"])-x0)/sx
    paper = (int(row["y"])-y0)/sy
    r = old.db_to_r(db)
    d = offset(n, r, kind)
    g = old.g_opt_n(n, r)
    x, p = covariance(n, r, d)
    vx, vp = noise(x, p, g)
    actual = fidelity(vx, vp)
    literal = fidelity(vx, old.p_tot_variance(n, r, d, g))
    # Check a closed horizontal window within the physical range.
    lo, hi = max(xr[0], db-5/sx), min(xr[1], db+5/sx)
    fmin, fmax = [theory(n, old.db_to_r(b), kind) for b in [lo, hi]]
    err = max(0., fmin-paper, paper-fmax)*abs(sy)
    return dict(**row, db=db, paper=paper, calculated=actual, diff=actual-paper,
                vertical_units=(actual-paper)*abs(sy), box_error=err, in_box=int(err <= 5),
                via_eq8=literal, eq8_diff=literal-paper, network_error=abs(actual-theory(n, r, kind)),
                local_variance_diff=x[0, 0]-p[0, 0])


def write_rows(path, rows):
    with path.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def pt_min(x, p):
    # No x-p correlations. Transposition reverses p of just the first mode.
    pt = p * np.array([[1, -1], [-1, 1]])
    return math.sqrt(np.linalg.eigvals(x @ pt).real.min())


def network_case(n, r, n1=1., n2=1.):
    x, p = covariance(n, r, 0., n1, n2)
    # Homodyne the N-2 helpers. Regress their momenta out of the remaining two modes.
    localized = p[:2, :2].copy()
    if n > 2:
        coeff = np.linalg.solve(p[2:, 2:], p[2:, :2])
        localized -= p[:2, 2:] @ coeff
        gains = -coeff.sum(axis=1)
        g = gains.mean()
        g_error = max(abs(gains - old.g_opt_n(n, r, n1, n2)))
    else:
        g, g_error = 0., 0.
    vx, vp = noise(x, p, g)
    # d multiplies position and momentum variances by exp(+2d) and exp(-2d).
    d = .25 * math.log(vp/vx)
    optimum = fidelity(vx*math.exp(2*d), vp*math.exp(-2*d))
    raw_eta = pt_min(x[:2, :2], localized)
    # Equivalent symmetric pair eigenvalues after PT. Norms in the source basis preserve
    # the small difference-mode variance even when the output variances are very large.
    u = splitter(n)
    xrows = u[:2] * np.sqrt([n1*math.exp(2*r)] + [n2*math.exp(-2*r)]*(n-1))
    prows = u * np.sqrt([n1*math.exp(-2*r)] + [n2*math.exp(2*r)]*(n-1))
    cond = prows[:2] - coeff.T @ prows[2:] if n > 2 else prows
    eta = min(np.linalg.norm(xrows[0]+s*xrows[1])*np.linalg.norm(cond[0]-s*cond[1])/2
              for s in (1, -1))
    et = max(0., 2*optimum-1)
    ef = old.entropy_f(min(1., eta))
    f_from_et = old.entropy_f((1-et)/(1+et))
    return dict(N=n, r=r, n1=n1, n2=n2, gain=g if n > 2 else None, d=d, eta=eta, fidelity=optimum,
                ET=et, EF=ef, raw_eta_error=abs(raw_eta-old.eta_n(n, r, n1, n2)),
                raw_EF_error=abs(old.entropy_f(min(1.,raw_eta))-f_from_et), literal_eq3=max(0., old.entropy_f(eta)),
                gain_error=g_error, d_error=abs(d-old.d_opt_n(n, r, n1, n2)),
                eta_error=abs(eta-old.eta_n(n, r, n1, n2)), F_error=abs(optimum-old.fidelity_opt(n, r, n1, n2)),
                ET_error=abs(et-old.entanglement_of_teleportation(n, r, n1, n2)), EF_error=abs(ef-f_from_et))


def residual(db):
    r = old.db_to_r(db)
    x, p = covariance(3, r, 0.)
    full = math.acosh(max(1., math.sqrt(x[0, 0]*p[0, 0])))
    pair = max(0., -math.log(pt_min(x[:2, :2], p[:2, :2])))
    value = full**2 - 2*pair**2
    et = old.entanglement_of_teleportation(3, r)
    paper = old.contangle_from_et(et)
    # In the printed log the numerator subtracts nearly equal numbers as ET tends to 1.
    den = et**2+4*et+1
    stable = math.asinh(2*math.sqrt(2)*et/((1-et)*math.sqrt(den)))**2 - .5*math.log((1+et*et)/den)**2
    with localcontext() as ctx:
        ctx.prec = 50
        t = Decimal.from_float(et)
        a = 2*Decimal(2).sqrt()*t-(t+1)*(1+t*t).sqrt()
        b = (t-1)*(t*t+4*t+1).sqrt()
        exact = float((a/b).ln()**2 - ((1+t*t)/(t*t+4*t+1)).ln()**2/2)
    return dict(db=db, ET=et, full=full, pair=pair, calculated=value, paper=paper, diff=value-paper,
                stable=stable, decimal50=exact, stable_diff=value-stable, exact_diff=value-exact)


def inset_case(db):
    r = old.db_to_r(db)
    d = offset(3, r, "unbiased")
    u = math.exp(2*(r-d))
    eq27 = (1-u*u + math.sqrt(1-u*u + u**4))/u
    return dict(db=db, bowen_error=abs(eq27-math.exp(-2*(r+d))),
                **{kind: theory(3, r, kind) for kind in ("optimal", "unbiased", "equal")})


def boundaries():
    # For z=exp(2r)>1, F_equal < 1/2 iff N > 2(3*z-1)(z+1)/(z-1).
    def level(db):
        return old.fidelity_equal_squeezers(30, old.db_to_r(db))-.5
    limits = []
    for n in old.NS:
        for bath in [1., 1.5]:
            r = 12.
            g = old.g_opt_n(n, r, bath, bath)
            vx = 2*bath*math.exp(-4*r)
            vp = old.p_tot_variance(n, r, -r, g, bath, bath)*4/n
            limits.append(abs(fidelity(vx, vp) - 1/math.sqrt(1+n*bath/2)))
    return dict(n30_crossings_db=[brentq(level, .1, 3.5), brentq(level, 3.5, 15)],
                n_threshold=16+8*math.sqrt(3), n30_at_3_5db=float(old.fidelity_equal_squeezers(30, old.db_to_r(3.5))),
                n30_at_3db=float(old.fidelity_equal_squeezers(30, old.db_to_r(3))),
                r1_zero_error=max(limits))


def summarize(rows):
    def group(pts):
        return dict(count=len(pts), within_one=sum(int(abs(r["vertical_units"]) <= 1) for r in pts),
                    within_five=sum(int(abs(r["vertical_units"]) <= 5) for r in pts),
                    within_box=sum(r["in_box"] for r in pts),
                    max_diff=max(abs(r["diff"]) for r in pts),
                    max_eq8_diff=max(abs(r["eq8_diff"]) for r in pts))
    return {tag: group([r for r in rows if (str(r["N"]) if r["panel"] == "main" else r["resource"]) == tag])
            for tag in [*map(str, old.NS), "optimal", "unbiased", "equal"]}


def thermal_example():
    """Special case with a pure collective mode. The tail bound requires exact vacuum support."""
    from scipy.integrate import quad
    r = .25
    state = network_case(3, r, 1., 2.)
    d = state["d"]
    x, p = covariance(3, r, d, 1., 2.)
    scale = math.exp(-2*(r+d))
    x, p = scale*x, p/scale
    collective = np.ones(3)/math.sqrt(3)
    if max(np.linalg.norm(q @ collective-collective) for q in (x, p)) > 1e-12:
        raise ValueError("The symmetric mode is not vacuum")
    vv, pt = [], []
    for i in range(3):
        contrast = np.roll([2., -1., -1.], i)/math.sqrt(6)
        vv.append(float(contrast @ x @ contrast))
        flip = np.eye(3)
        flip[i, i] = -1
        pt.append(math.sqrt(np.linalg.eigvals(x @ flip @ p @ flip).real.min()))
    tails = []
    for width in range(1, 6):
        bound = math.erfc(width/math.sqrt(2))
        total = sum(math.erfc(width/math.sqrt(2*v)) for v in vv)
        integrated = sum(quad(lambda t: math.sqrt(2/(math.pi*v))*math.exp(-t*t/(2*v)),
                              width, np.inf, epsabs=1e-17, epsrel=1e-13)[0] for v in vv)
        tails.append(dict(L=width, biseparable_min=bound, total=total,
                          integral=integrated, difference=total-bound))
    return dict(optimal=state, variance=vv, min_pt_per_cut=pt,
                x_collective=float(collective @ x @ collective), p_collective=float(collective @ p @ collective),
                eta_squared_exact=6/(2*math.e+0.5), tails=tails,
                interval_open_closed=[math.log(2)/4, math.log(2.75)/4])


def make_plot(path, rows, inset):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax, zoom) = plt.subplots(1, 2, figsize=(11, 4.7), layout="constrained")
    colors = ["#145374", "#b33d41", "#137967", "#926020", "#7b539e", "#415064"]
    for n, col in zip(old.NS, colors):
        pts = [r for r in rows if r["N"] == n and r["panel"] == "main"]
        db = np.linspace(0, 20, 500)
        ax.plot(db, old.fidelity_opt(n, old.db_to_r(db)), label=f"N = {n}", color=col)
        ax.scatter([r["db"] for r in pts], [r["paper"] for r in pts], facecolors="none",
                   edgecolors=col, s=19)
    for tag, label, color, style in zip(["optimal", "unbiased", "equal"],
                                       ["Optimal", "Bowen unbiased", "Equal squeezing"], colors, ["-", "--", ":"]):
        pts = [r for r in rows if r["resource"] == tag and r["panel"] == "inset"]
        zoom.plot([r["db"] for r in inset], [r[tag] for r in inset], style, color=color, label=label)
        zoom.scatter([r["db"] for r in pts], [r["paper"] for r in pts], facecolors="none",
                     edgecolors=color, s=20)
    ax.set(title="Fig. 1    Pure resources", xlabel="Average squeezing (dB)", ylabel="Optimal fidelity")
    zoom.set(title="Inset    Three-user network", xlabel="Average squeezing (dB)", ylabel="Fidelity")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    zoom.legend(loc="upper left", frameon=False, fontsize=9)
    for a in (ax, zoom):
        a.grid(axis="y", alpha=.2)
        a.spines[["right", "top"]].set_visible(False)
    fig.suptitle("Coherent-state teleportation    /    circles: original figure     lines: network")
    fig.savefig(path, dpi=155)
    plt.close(fig)


def run(output, eps=None, plot=False):
    out = output.parent
    out.mkdir(exist_ok=True, parents=True)
    if eps:
        source = read_eps(eps)
        write_rows(out / "vertices.csv", source)
    else:
        with (BASE/"vertices.csv").open() as f:
            source = [dict(r, N=int(r["N"]), x=int(r["x"]), y=int(r["y"])) for r in csv.DictReader(f)]
    rows = [compare(pt) for pt in source]
    fitted = [compare(pt, True) for pt in source]
    inset = [inset_case(i/1000) for i in range(4900, 5101)]
    net = [network_case(r["N"], old.db_to_r(r["db"])) for r in rows if r["panel"] == "main"]
    extra = [network_case(n, r, a, b) for n in old.NS
             for a, b in [(1, 1), (1.5, 1.5), (2, 1), (1, 2)] for r in [.25, .5, 1.]]
    tau = [residual(i/10) for i in range(201)]
    for name, data in [("figure", rows), ("inset", inset), ("network", net), ("thermal", extra), ("tau", tau)]:
        write_rows(out / (name+".csv"), data)
    metrics = dict(
        paths=summarize(rows), box_pass=sum(r["in_box"] for r in rows),
        fit_all_ticks_box_pass=sum(r["in_box"] for r in fitted),
        within_five=sum(int(abs(r["vertical_units"]) <= 5) for r in rows),
        within_one=sum(int(abs(r["vertical_units"]) <= 1) for r in rows),
        printed_eq8_within_five=sum(int(abs(r["eq8_diff"])*(2884 if r["panel"] == "main" else 46500) <= 5)
                                     for r in rows),
        network_figure_max_error=max(r["network_error"] for r in rows),
        min_advantage={k: min(r["optimal"]-r[k] for r in inset) for k in ("unbiased", "equal")},
        bowen_eq27_error=max(r["bowen_error"] for r in inset), at_5db=inset[100],
        boundary=boundaries(), example=thermal_example(),
        network_errors={k: float(max(r[k] for r in net+extra)) for k in net[0] if k.endswith("_error")},
        direct_spectrum_failures={k: sum(int(r[k] > 1e-11) for r in net+extra)
                                  for k in ("raw_eta_error", "raw_EF_error")},
        literal_separable_failures=sum(int(r["eta"] > 1 and r["literal_eq3"] > 1e-11) for r in extra),
        tau_max={k: max(abs(r[k]) for r in tau) for k in ("diff", "stable_diff", "exact_diff")},
        tau_raw_fails=[r["db"] for r in tau if abs(r["diff"]) > 1e-11],
        tau_increasing=all(a["calculated"] < b["calculated"] for a, b in zip(tau, tau[1:])))
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    if plot:
        make_plot(out / "figure.png", rows, inset)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--eps", type=Path)
    parser.add_argument("--output", type=Path, default=BASE / "metrics.json")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.eps, args.plot)
