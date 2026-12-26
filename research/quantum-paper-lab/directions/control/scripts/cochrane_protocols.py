"""Cochrane et al., quant-ph/0108051v1. Original path extraction and two CV protocols."""
import argparse
import csv
import json
import math
from pathlib import Path
import re

import numpy as np
from scipy.optimize import brentq, least_squares, minimize_scalar
from scipy.special import gammaln, roots_hermite

import cochrane_conditional_epr as old

BASE = Path(__file__).resolve().parents[1] / "results/cochrane-protocols-20261226"
NAMES = {2: "photonDistn", 3: "entropyLambda", 4: "gainCohst", 5: "gainCondCohst",
         6: "jointPhaseDistn", 7: "ndiffpsumk0", 8: "ndiffpsumk5", 9: "definitelyQuantum"}


def eps_curves(text, n):
    # MATLAB's MP consumes the last pair as the initial point, then takes increments off the stack.
    paths = []
    for part in text.split(f" {n} MP stroke")[:-1]:
        coords = re.search(r"((?:-?\d+\s+){"+str(2*n-1)+r"}-?\d+)$", part)
        delta = np.array(coords[1].split(), int).reshape(n, 2)
        paths.append(np.cumsum(delta[::-1], axis=0).tolist())
    markers = re.findall(r"\b36\s+36\s+(\d+) +(\d+) FO", text)
    if markers:
        paths.append([[int(x), int(y)] for x, y in markers])
    if len(paths) not in (2, 3) or any(len(a) != n for a in paths):
        raise ValueError("Invalid MP path or circle count")
    return paths


def extract(source):
    data = {}
    for fig, name in NAMES.items():
        text = (source / (name+".ps")).read_text(encoding="latin1")
        if fig == 6:
            # Each cell has four shared corners, with lambda traversed back to front.
            polys = re.findall(r"^([.\d ]+) Mtetra$", text, re.M)
            grid = np.full((51, 51, 2), np.nan)
            for i, poly in enumerate(polys):
                row, col = divmod(i, 50)
                for (dy, dx), pair in zip([(1, 0), (0, 0), (0, 1), (1, 1)],
                                          np.array(poly.split(), float).reshape(4, 2)):
                    cur = grid[row+dy, col+dx]
                    if np.isfinite(cur[0]) and not np.array_equal(cur, pair):
                        raise ValueError("Broken phase mesh")
                    cur[:] = pair
            if not np.all(np.isfinite(grid)):
                raise ValueError("Incomplete phase mesh")
            axes = text.split("% Start of Graphics")[1].split(" Mtetra")[0]
            segments = np.array(re.findall(r"^([\d.]+) ([\d.]+) m\n([\d.]+) ([\d.]+) L$", axes, re.M),
                                float).reshape(-1, 2, 2)
            ticks = segments[np.linalg.norm(segments[:, 1]-segments[:, 0], axis=1)<.01, 0]
            data["6"] = dict(grid=grid.tolist(), ticks=ticks.tolist())
        elif fig == 9:
            paths = re.findall(r"^([\d.]+ [\d.]+ m\n(?:[\d.]+ [\d.]+ l\n){19,})S$", text, re.M)
            shade = text.split("%AI3_Note:")[-1].split("\nF\n")[0]
            data["shade"] = np.array(re.findall(r"([\d.]+) ([\d.]+) [ml]", shade), float).tolist()
            data["9"] = [np.array(re.findall(r"([\d.]+) ([\d.]+) [ml]", s), float).tolist() for s in paths]
        else:
            data[str(fig)] = eps_curves(text, 36 if fig == 2 else (99 if fig in (7, 8) else 50))
    return data


def camera(ticks):
    # Major and minor tick labels in the order used by Mathematica. Include the eight box corners.
    phi = [-2, 0, 2, -1.5, -1, -.5, .5, 1, 1.5, -2.5, -3, 2.5, 3]
    lam = [.2, .4, .6, .8, .25, .3, .35, .45, .5, .55, .65, .7, .75, .15, .1, .85]
    height = [0, 10, 20, 30, 2, 4, 6, 8, 12, 14, 16, 18, 22, 24, 26, 28, 32, 34, 36, 38]
    corners = [[.03716, .25514], [.68874, 0], [.40529, .59895], [.96935, .42924],
               [0, .48963], [.70298, .24544], [.39787, .81114], [1, .6535]]
    xy = np.array(ticks + corners)
    def world(box):
        a, b, c, d, e, f = box
        return np.array([[p, c, e, 1] for p in phi] + [[b, l, e, 1] for l in lam]
                        + [[a, c, z, 1] for z in height] +
                        [[x, y, z, 1] for z in (e, f) for y in (c, d) for x in (a, b)])

    def project(box):
        w = world(box)
        m = np.column_stack([np.vstack([np.kron(np.eye(2), r) for r in w]),
                             -xy.reshape(-1, 1)*np.repeat(w[:, :3], 2, axis=0)])
        p = np.r_[np.linalg.lstsq(m, xy.ravel(), rcond=None)[0], 1].reshape(3, 4)
        projected = w @ p.T
        return p, projected[:, :2]/projected[:, 2:] - xy

    box = least_squares(lambda b: project(b)[1].ravel(), [-math.pi, math.pi, .1, .9, -1., 39.]).x
    p, errors = project(box)
    return box, p, max(np.linalg.norm(errors, axis=1))


def phase(phi, lam):
    return (1-lam**2)**3 / ((1+lam**2)*(1-2*lam*math.cos(phi)+lam**2)**2)


def phase_mesh(data):
    box, p, err = camera(data["ticks"])
    rows = []
    for lam, line in zip(np.linspace(.9, .1, 51), data["grid"]):
        for phi, uv in zip(np.linspace(-math.pi, math.pi, 51), line):
            value = phase(phi, lam)
            origin = p @ [phi, lam, 0., 1.]
            a = p[:2, 2] - np.array(uv)*p[2, 2]
            paper = a @ (np.array(uv)*origin[2]-origin[:2]) / (a @ a)
            point = origin + value*p[:, 2]
            rows.append(dict(lam=lam, phi=phi, paper=paper, computed=value, diff=value-paper,
                             projection_error=np.linalg.norm(point[:2]/point[2]-uv)))
    return box, err, rows


def coherent(lam, g, gamma, subtracted, alpha=3.):
    """Complete the square in u=alpha-beta, retaining the full (1+lambda u v*) factor."""
    a = 1-lam*lam
    delta = gamma-g*alpha
    t = 1/(a+(g-lam)**2)
    m = (lam-g)*delta*t
    v = delta+g*m
    env = t*math.exp(-delta**2*a*t)
    if not subtracted:
        return a*env
    bracket = 1 + 2*lam*(m*v+g*t) + lam*lam*((m*v)**2 + (v+g*m)**2*t + 2*(g*t)**2)
    return env*a**3/(1+lam**2)*bracket


def integrate(lam, g, gamma, subtracted, alpha, parity=0, order=64):
    """Integrate the transition amplitude from displaced coherent states, including their phases."""
    x, w = roots_hermite(order)
    precision = 1 + g*g - 2*lam*g
    beta = (x[:, None] + 1j*x[None, :])/math.sqrt(precision)
    terms = [(1, 1), (-1, parity)] if parity else [(1, 1)]
    amp = np.zeros_like(beta)
    for sa, wa in terms:
        for sb, wb in terms:
            a, b = sa*alpha, sb*gamma
            u, v = a-beta, b-g*beta
            phase_shift = np.imag(beta*(g*np.conj(b)-np.conj(a)))
            overlap = lam*u*np.conj(v)
            amp += wa*wb*np.exp((precision*abs(beta)**2-abs(u)**2-abs(v)**2)/2 +
                                overlap + 1j*phase_shift)*(1+overlap if subtracted else 1)
    if parity:
        for z in (alpha, gamma):
            amp /= math.sqrt(2*(1+parity*math.exp(-2*abs(z)**2)))
    norm = (1-lam*lam)**3/(1+lam*lam) if subtracted else 1-lam*lam
    return float(norm*(w @ (abs(amp)**2) @ w)/(math.pi*precision))


def number(lam, k, kind, literal=False):
    n = np.arange(96)
    m = n+k+(kind == "added")
    prob = np.exp(-9+m*math.log(9)-(2 if literal else 1)*gammaln(m+1))
    resource = lam**n if kind == "standard" else (n+1)*lam**n
    return (prob @ resource)**2/(prob @ (resource**2))


def source_entropy(lam, subtracted):
    if subtracted:
        return old.entropy_photon_subtracted(float(lam), 4096)*math.log(2)
    return old.entropy_tmsv(float(lam))*math.log(2)


def curves(data):
    rows = []
    for fig in (2, 3, 4, 5, 7, 8, 9):
        for line, points in enumerate(data[str(fig)]):
            for i, (px, py) in enumerate(points):
                scale = 4226.
                paper = (4615-py)/scale
                other = None
                diagnostic = None
                if fig == 2:
                    tag = ("subtracted", "added", "standard")[line]
                    l = .8178
                    x, tick = i, i/40
                    scale /= .35
                    paper *= .35
                    if line == 2:
                        value = (1-l*l)*l**(2*i)
                        other = (1-l*l)*l**i
                    else:
                        j = i-line
                        amp = math.sqrt((1-l*l)**3/(1+l*l))*(j+1)*l**j
                        value, other = amp**2, amp
                elif fig == 3:
                    tag = ("standard", "subtracted")[line]
                    x, tick = (i+50)/100, i/50
                    scale /= 6
                    paper *= 6
                    value = source_entropy(x, line)
                    other = value/math.log(2)
                    if line:
                        diagnostic = old.entropy_photon_subtracted(x, 501)*math.log(2)
                elif fig in (4, 5):
                    g = 1. if not line else (.5 if fig == 4 else .7)
                    tag = f"g={g:g}"
                    x, tick = i/10, i/50
                    value = coherent(.5, g, x, fig == 5)
                    other = integrate(.5, g, x, fig == 5, 3.)
                elif fig in (7, 8):
                    tag = ("subtracted", "added", "standard")[line]
                    x = tick = (i+1)/100
                    k = 0 if fig == 7 else 5
                    value = old.number_phase_fidelity(x, 3., k, ("ps","pa","std")[line])
                    other = number(x, k, tag, True)
                    diagnostic = number(x, k, tag)
                else:
                    x = [.01, *[j/20 for j in range(1, 20)], .99][i]
                    tag = ("standard", "subtracted", "threshold")[line]
                    tick = x
                    scale = 2*(596.083-243.9167)
                    paper = .5+(py-243.9167)/scale
                    value = 2/3 if line == 2 else coherent(x, 1., 3., line)
                dx = px-(899+5356*tick) if fig != 9 else px-(92.9168+(539.25-92.9168)*tick)
                rows.append(dict(fig=fig, series=tag, x=x, paper=paper, computed=value, diff=value-paper,
                                 dx=dx, dy=(value-paper)*scale, comparison=other, diagnostic=diagnostic))
    return rows


def characteristic(lam, alpha, parity, subtracted):
    """Independent unit-gain comparison using the resource characteristic function."""
    from dellanno_nongaussian_teleportation import GX, GY, GW, chi_resource
    z = GX+1j*GY
    if parity:
        plus = z*np.conj(alpha)
        chi = (np.cos(2*plus.imag) +
               parity*math.exp(-2*abs(alpha)**2)*np.cosh(2*plus.real))/(1+parity*math.exp(-2*abs(alpha)**2))
    else:
        chi = 1.
    kind = "photon_subtracted" if subtracted else "gaussian"
    return float(np.sum(GW * chi**2 * chi_resource(kind, z, math.atanh(lam))))


def examples():
    rows = []
    for parity, lam, alpha, ref in [(0, .8, 1.5, [.9000, .9246]), (1, .8, 1.5, [.6389, .7531]),
                                    (-1, .8178, 1.5j, [.6453, .7589])]:
        for sub in (False, True):
            v = integrate(lam, 1., alpha, sub, alpha, parity, 96)
            cf = characteristic(lam, alpha, parity, sub)
            rows.append(dict(parity=parity, lam=lam, alpha=str(alpha), subtracted=int(sub), paper=ref[sub],
                             computed=v, diff=v-ref[sub], characteristic=cf, cf_error=abs(v-cf),
                             convergence=abs(v-integrate(lam, 1., alpha, sub, alpha, parity, 48))))
    return rows


def herald(lam, theta):
    """Two lossless taps. Reflectivity angle theta, condition on the same event at each tap."""
    r, t = math.sin(theta), math.cos(theta)
    k = np.arange(200)
    src = (1-lam**2)*lam**(2*k)
    plus = np.sum(src * ((k+1)*r*r*t**(2*k))**2)
    minus = np.sum(src[1:] * (k[1:]*r*r*t**(2*k[1:]-2))**2)
    printed = (1+lam*lam)/(1-lam*lam)**3
    return dict(lam=lam, theta=theta, printed_coeff=printed, added=plus/theta**4, subtracted=minus/theta**4,
                limit_added=printed*(1-lam*lam), limit_subtracted=printed*(1-lam*lam)*lam**2)


def gain_scan():
    # gamma = g*alpha is the center of each plotted profile. Check against the entire plotted grid.
    grid = [dict(g=i/10, gamma=j/10, fidelity=coherent(.5, i/10, j/10, True))
            for i in range(16) for j in range(50)]
    best = max(grid, key=lambda r: r["fidelity"])
    fit = minimize_scalar(lambda g: -coherent(.5, g, 3*g, True), bounds=(0., 1.5),
                          method="bounded", options=dict(xatol=1e-14))
    return grid, dict(grid_peak=best, center_g=float(fit.x), center_gamma=float(3*fit.x),
                      center_peak=float(-fit.fun))


def quantum_window():
    def improvement(l):
        return coherent(l, 1., 3., True)-(1+l)/2
    absolute = minimize_scalar(lambda l: -improvement(l), bounds=(0, .99), method="bounded",
                               options=dict(xatol=1e-14))
    relative = minimize_scalar(lambda l: -2*improvement(l)/(1+l), bounds=(0, .99), method="bounded",
                               options=dict(xatol=1e-14))
    x = float(absolute.x)
    return dict(left_open=brentq(lambda l: coherent(l, 1., 3., True)-2/3, .01, .95),
                right_closed=1/3, absolute_at=x, absolute=float(-absolute.fun), relative=float(-2*absolute.fun/(1+x)),
                relative_at=float(relative.x), relative_peak=float(-relative.fun))


def stats(rows):
    results = {}
    for fig, label in dict.fromkeys((r["fig"], r["series"]) for r in rows):
        pts = [r for r in rows if r["fig"] == fig and r["series"] == label]
        def within(tol):
            return sum(int(max(abs(r["dx"]), abs(r["dy"])) <= tol) for r in pts)
        results[f"{fig}_{label}"] = dict(count=len(pts), passed=within(.25 if fig == 9 else 1),
                                          half_line=within(.25 if fig == 9 else 3),
                                          max_diff=max(abs(r["diff"]) for r in pts),
                                          x_error=max(abs(r["dx"]) for r in pts))
    return results


def diagnostic_stats(rows):
    def select(f, name=None):
        return [r for r in rows if r["fig"] == f and (name is None or r["series"] == name)]
    first = select(2, "standard")
    ent = select(3, "subtracted")
    data = dict(photon_sums={k: sum(r["paper"] for r in select(2, k))
                             for k in ("standard", "subtracted", "added")},
                lam_from_p0=math.sqrt(1-first[0]["paper"]),
                lam_from_ratio=first[1]["paper"]/first[0]["paper"],
                fig2_alternative_error=max(abs(r["comparison"]-r["paper"]) for r in select(2)),
                entropy_501_pass=sum(int(abs(r["diagnostic"]-r["paper"])*4226/6 <= 1) for r in ent),
                entropy_cutoffs=[n for n in range(450, 551)
                                 if all(abs(old.entropy_photon_subtracted(r["x"],n)*math.log(2)-r["paper"])
                                        *4226/6 <= 1 for r in ent)],
                min_entropy_gain=min(r["computed"]-s["computed"] for r, s in zip(ent, select(3, "standard"))),
                integration_error=max(abs(r["comparison"]-r["computed"]) for r in select(4)+select(5)),
                number_error=max(abs(r["computed"]-r["diagnostic"]) for r in select(7)+select(8)),
                eq63_literal_pass=sum(int(abs(r["comparison"]-r["paper"])*4226 <= 1)
                                      for r in select(7)+select(8)))
    for fig in (7, 8):
        names = ("standard", "subtracted", "added")
        vals = np.array([[r["computed"] for r in select(fig, k)] for k in names])
        data[f"fig{fig}"] = dict(peaks={k: [float((v.argmax()+1)/100),float(v.max())] for k,v in zip(names, vals)},
                                 wins={f"{names[i]}_over_{names[j]}": int(sum(vals[i]>vals[j]))
                                       for i,j in ((1,0),(2,0),(2,1))})
    return data


def plot_results(out, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.5), layout="constrained")
    for ax, f, title in zip(axes.flat, (4,5,9,7,8,3),
                            ("Standard", "Photon subtraction", "Quantum window",
                             "Number difference k = 0", "Number difference k = 5", "Entropy")):
        group = [r for r in rows if r["fig"] == f]
        if f == 9:
            ax.axvspan(quantum_window()["left_open"],1/3,color="#cae6d4",alpha=.7)
        for tag, col in zip(dict.fromkeys(r["series"] for r in group), ["#1b5f88","#c14943","#677c41"]):
            pts = [r for r in group if r["series"] == tag]
            x = [r["x"] for r in pts]
            ax.plot(x, [r["computed"] for r in pts], color=col, lw=1.5, label=tag)
            ax.scatter(x, [r["paper"] for r in pts], edgecolors=col, facecolors="none", s=14, lw=.7)
        ax.set(title=f"Fig. {f}    {title}", xlabel="Comparison amplitude γ" if f in (4,5) else "Squeezing λ",
               ylabel="Entropy (nat)" if f == 3 else "Fidelity")
        ax.grid(axis="y", alpha=.2)
        ax.spines[["right","top"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8, loc="upper left" if f in (3,7,8) else "upper right" if f != 9 else "lower right")
    fig.suptitle("Conditional teleportation     /     lines: calculation     circles: original figure")
    fig.savefig(out/"protocols.png", dpi=145)
    plt.close(fig)


def save(path, rows):
    with path.open("w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def run(output, source=None, plot=False):
    out = output.parent
    out.mkdir(parents=True, exist_ok=True)
    if source:
        data = extract(source)
        (out/"vertices.json").write_text(json.dumps(data, separators=(",", ":"))+"\n")
    else:
        data = json.loads((BASE/"vertices.json").read_text())
    rows = curves(data)
    box, err, mesh = phase_mesh(data["6"])
    cases = examples()
    grid, gains = gain_scan()
    counts = [herald(lam,t) for lam in (.5, .8) for t in (1e-2, 1e-3, 1e-4, 1e-5)]
    for name, table in [("curves",rows), ("phase",mesh), ("examples",cases), ("grid",grid), ("herald",counts)]:
        save(out/(name+".csv"), table)
    zs = [r for r in mesh if abs(r["phi"]) < 1e-10]
    metrics = dict(curves=stats(rows), diagnostics=diagnostic_stats(rows), gains=gains, window=quantum_window(),
                   shade_range=[(x-92.9168)/(539.25-92.9168) for x in (min(v[0] for v in data["shade"]),
                                                                     max(v[0] for v in data["shade"]))],
                   examples_pass=sum(int(abs(r["diff"])<=.00005) for r in cases),
                   cf_error=max(r["cf_error"] for r in cases), convergence=max(r["convergence"] for r in cases),
                   phase=dict(estimated_box=box.tolist(), fit_error=err, mesh_count=len(mesh),
                              passed=sum(int(r["projection_error"]<=1e-4) for r in mesh),
                              max_projection_error=max(r["projection_error"] for r in mesh),
                              max_height_error=max(abs(r["diff"]) for r in mesh),
                              peaks=[zs[-1]["computed"], zs[0]["computed"]],
                              sharpening=all(a["computed"]>b["computed"] for a,b in zip(zs,zs[1:])),
                              finite_sum_error=max(abs(old.phase_sum_prob(r["phi"],r["lam"])-r["computed"])
                                                   for r in mesh)))
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    if plot:
        plot_results(out, rows)
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path)
    parser.add_argument("--output", type=Path, default=BASE/"metrics.json")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.source, args.plot)
