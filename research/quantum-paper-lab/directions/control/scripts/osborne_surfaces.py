"""Osborne and Nielsen, quant-ph/0202162v1. Compare the seven MATLAB EPS figures."""
import argparse
import csv
import json
from functools import lru_cache
from pathlib import Path
import re

import numpy as np
from scipy.optimize import brentq, minimize_scalar

import osborne_nielsen_ising_entanglement as old

BASE = old.ROOT / "results/osborne-surfaces-20261226"


def paths(body):
    """Matlab MP consumes the starting point and relative steps in stack order."""
    for match in re.finditer(r"^((?:-?\d+\s+)+)(\d+) MP", body, re.M):
        n = int(match[2])
        v = np.array(match[1].split(), dtype=int).reshape(n, 2)
        yield np.cumsum(v[::-1], axis=0).tolist()


def mesh(triangles, fig):
    """Use edge displacement in x only. Height does not affect the x projection."""
    assert len(triangles) == 2*29*19
    adj = {}
    for tri in triangles:
        for p, q in zip(tri, tri[1:]+tri[:1]):
            x = q[0]-p[0]
            if abs(x) in ((47, 48) if fig == 7 else (48, 49)):
                step = (1, 0)
            elif abs(x) in ((44, 45) if fig == 7 else (41, 42)):
                step = (0, -1)
            else:
                continue
            a, b = sorted((tuple(p), tuple(q)))
            adj.setdefault(a, []).append((b, step))
            adj.setdefault(b, []).append((a, (-step[0], -step[1])))
    todo = [min(adj)]
    grid = {todo[0]: (1, 20)}
    while todo:
        p = todo.pop()
        i, j = grid[p]
        for q, (u, v) in adj[p]:
            if q not in grid:
                todo.append(q)
            assert grid.setdefault(q, (i+u, j+v)) == (i+u, j+v)
    assert len(grid) == 600 and set(grid.values()) == {(i, j) for i in range(1, 31) for j in range(1, 21)}
    return sorted([[i, j, x, y] for (x, y), (i, j) in grid.items()])


def extract(src):
    out = {}
    for fig in range(1, 8):
        body = (src / f"fig{fig}.eps").read_text("latin1").split("gs 382 181 2276 1972 MR c np\n", 1)[1]
        lines = list(paths(body))
        if fig >= 4:
            out[str(fig)] = mesh(lines, fig)
        else:
            out[str(fig)] = lines[0]
            if fig == 1:
                dashed = []
                for segment in lines[:0:-1]:
                    assert not dashed or dashed[-1] == segment[0]
                    dashed.extend(segment[1:] if dashed else segment)
                out["1b"] = dashed
    return out


def axes(fig, i, j):
    if fig == 7:
        x, y, tilt, depth = 1225, 2152, (1432, -577), (-843, -980)
        u, v, height = i/30, (j-1)/19, 414/.005
    else:
        x, y, tilt, depth = 1204, 2152, (1453, -562), (-822, -993)
        u, v, height = i/30, j/20, 416/(.2 if fig == 5 else .4)
    return (u*(4 if fig < 6 else 2.5), v*(.2 if fig == 7 else 1),
            x+tilt[0]*u+depth[0]*v, y+tilt[1]*u+depth[1]*v, height)


@lru_cache(None)
def nodes(order):
    from scipy.special import roots_legendre
    z, w = roots_legendre(order)
    u = (z+1)*np.pi/2
    return 2*np.sin(u/2)**2, np.sin(u), np.cos(np.outer(np.arange(-2, 3), u)), np.sin(np.outer(np.arange(-2, 3), u)), w/2


def xx_kernel(lam, n):
    """Zero-temperature gamma=0. Integrate the sign on both sides of the Fermi point."""
    if lam <= 1:
        return float(n == 0)
    phi = np.arccos(-1/lam)
    if n == 0:
        return 2*phi/np.pi-1
    return 2*np.sin(n*phi)/(n*np.pi)


@lru_cache(maxsize=12000)
def kernel(lam, gamma=1., temp=0., order=384):
    if gamma == 0 and temp == 0:
        return np.array([xx_kernel(lam, n) for n in range(-2, 3)])
    if gamma == 1 and lam == 1 and temp == 0:
        n = np.arange(-2, 3)
        return (-1.)**n/(np.pi*(n+.5))
    # u = pi-phi avoids cancellation in omega at the critical point.
    t, s, cos, sin, w = nodes(order)
    a, b = (1-lam)+lam*t, gamma*lam*s
    omega = np.hypot(a, b)
    weight = w/omega
    if temp:
        weight *= np.tanh(omega/(2*temp))
    return ((cos*a+sin*b)@weight)*[1, -1, 1, -1, 1]


def pairs(g, r, literal=False):
    m = g[2]
    if r == 1:
        xx, yy = g[1], g[3]
    elif r == 2:
        xx, yy = g[1]**2-g[0]*m, g[3]**2-g[4]*m
    else:
        raise ValueError(r)
    zz = (4 if literal else 1)*m*m-g[2-r]*g[2+r]
    return concurrence(m, xx, yy, zz)


def concurrence(m, xx, yy, zz):
    # The two 2x2 blocks of the X state give both positivity and spin-flip branches.
    odd = 1-zz-abs(xx+yy)
    even = 1+zz-np.hypot(2*m, xx-yy)
    a = abs(xx-yy)-(1-zz)
    b = abs(xx+yy)-np.sqrt(max(0., (1+zz)**2-4*m*m))
    return max(a, b)/2, min(odd, even)/4


def corr(lam, r, gamma=1., temp=0., order=384):
    return max(0., pairs(kernel(lam, gamma, temp, order), r)[0])


def line_rows(v):
    rows = []
    for key, ymax in (("1", 1.), ("1b", 1.), ("2", .3), ("3", .005)):
        pts = v[key]
        for index, (x, y) in enumerate(pts):
            lam = (index+int(key in ("1", "3")))*(.004 if key == "1b" else .05)
            if key[0] == "1":
                mx = (1-lam**-2)**.125 if key == "1b" and lam > 1 else 0.
                value = old.binary_entropy(.5+.5*np.hypot(mx, kernel(lam)[2]))
            else:
                value = corr(lam, int(key)-1)
            target = ymax*(2152-y)/1971
            dx, dy = 382+2275*lam/4-x, (value-target)*1971/ymax
            rows.append(dict(fig=key, lam=lam, paper=target, computed=value, diff=value-target,
                             dx=dx, dy=dy, passed=bool(max(abs(dx), abs(dy)) <= (10.8 if key=="1b" else 6))))
    return rows


def surfaces(v):
    rows = []
    for fig in range(4, 8):
        r = 1+fig%2
        for i, j, x, y in v[str(fig)]:
            lam, second, xp, yp, scale = axes(fig, i, j)
            gamma, temp = (second, 0.) if fig < 6 else (1., second)
            g = kernel(lam, gamma, temp)
            raw, least = pairs(g, r)
            value = max(0., raw)
            other = corr(lam, r, gamma, temp/2)
            target = (yp-y)/scale
            dx, dy = xp-x, (value-target)*scale
            rows.append(dict(fig=fig, i=i, j=j, lam=lam, gamma=gamma, temp=temp,
                             paper=target, computed=value, diff=value-target, dx=dx, dy=dy,
                             passed=bool(max(abs(dx), abs(dy)) <= 6), hamiltonian=other,
                             dy_h=(other-target)*scale, min_eigen=least,
                             literal_min_eigen=pairs(g, r, literal=True)[1],
                             integration_diff=abs(corr(lam, r, gamma, temp, 768)-value)))
    return rows


def compare(rows, key, tolerance=6):
    dx = max(abs(row["dx"]) for row in rows)
    errors = [abs(row[key]) for row in rows]
    n = sum(max(abs(row["dx"]), err) <= tolerance for row, err in zip(rows, errors))
    return dict(points=len(rows), passed=int(n), max_dx=dx, max_dy=max(errors))


def rescale(rows):
    # Post hoc diagnostic. Separate projection ticks from the temperature samples.
    for row in rows:
        fig, lam, j = row["fig"], row["lam"], row["j"]
        if fig < 6:
            continue
        ymax = 1 if fig == 6 else .2
        scale = axes(fig, row["i"], j)[-1]
        t = lam*ymax*(j-1)/19
        r = fig-5
        g = kernel(lam, 1, t)
        raw, least = pairs(g, r)
        value = max(0., raw)
        row.update(T_grid=t/lam, T_eff=t, inferred=value, inferred_min_eigen=least,
                   inferred_diff=value-row["paper"], dy_grid=(value-row["paper"])*scale,
                   dy_lam=(corr(lam, r, 1, lam*row["temp"])-row["paper"])*scale,
                   dy_20=(corr(lam, r, 1, t*19/20)-row["paper"])*scale,
                   grid_integration_diff=abs(corr(lam, r, 1, t, 768)-value))


def critical_window():
    """Integrate the Ising modes at high precision on either side of the cusp."""
    import mpmath as mp
    rows = []
    with mp.workdps(42):
        def evaluate(d):
            lam = 1+d
            def g(n):
                if not d:
                    return (-1)**n/(mp.pi*(n+mp.mpf('.5')))
                def f(u):
                    return (mp.cos(n*u)-lam*mp.cos((n+1)*u))/mp.sqrt(d*d+4*lam*mp.sin(u/2)**2)
                return (-1)**n*mp.quad(f, [0, abs(d), mp.sqrt(abs(d)), mp.pi])/mp.pi

            a, b, m, e, f = map(g, range(-2, 3))
            xx, yy, zz = b*b-a*m, e*e-f*m, m*m-a*f
            c = max(abs(xx-yy)+zz-1, abs(xx+yy)-mp.sqrt((1+zz)**2-4*m*m))/2
            p = (1+mp.sqrt(m*m+((1-lam**-2)**mp.mpf('.25') if d > 0 else 0)))/2
            return c, -p*mp.log(p, 2)-(1-p)*mp.log(1-p, 2)
        c0, s0 = evaluate(0)
        for power in (2, 4, 6, 8, 10):
            for sign in (-1, 1):
                d = sign*mp.mpf(10)**(-power)
                c, s = evaluate(d)
                rows.append(dict(delta=float(d), delta_C2=float(c-c0), delta_S=float(s-s0)))
    return rows


def distance_scan():
    rows = []
    for lam, gamma in [(x/20, 1) for x in range(1, 81)]+[(1.0001, 0), (1.01, 0), (2, 0)]:
        if gamma == 0:
            g = {n: xx_kernel(lam, n) for n in range(-12, 13)}
        else:
            t, s, _, _, w = nodes(384)
            u = np.arccos(1-t)
            a = (1-lam)+lam*t
            w = w/np.hypot(a, lam*s)
            g = {n: (-1.)**n*(np.cos(n*u)*a+np.sin(n*u)*lam*s)@w for n in range(-12, 13)}
        for r in range(1, 13):
            def det(k):
                return np.linalg.det([[g[i-j+k] for i in range(r)] for j in range(r)])
            raw, least = concurrence(g[0], det(-1), det(1), g[0]**2-g[r]*g[-r])
            rows.append(dict(lam=lam, gamma=gamma, r=r, raw=raw, C=max(0., raw), min_eigen=least))
    return rows


def temperature():
    roots = []
    for i in range(1, 31):
        lam = i/12
        for r in [1, 2]:
            def raw(t):
                return pairs(kernel(lam, 1, t), r)[0]
            tc = brentq(raw, 0., 3.)
            roots.append(dict(lam=lam, r=r, T_c=tc, T_c_H=2*tc, T_c_grid=tc/lam,
                              gap=abs(1-lam), below=raw(tc-1e-5), above=raw(tc+1e-5)))
    prior = json.loads((old.BASE/"metrics.json").read_text())
    for item in prior["thermal_entanglement"]:
        lam = item["lam"]
        tc = brentq(lambda t: pairs(kernel(lam, 1, t), 1)[0], 0., 2.)
        item.update(zero=tc, change=tc-item["T_c"], at_point_one=corr(lam, 1, 1, .1))
    def fun(t):
        return pairs(kernel(1.4, 1, t), 1)[0]
    peak = minimize_scalar(lambda t: -fun(t), bounds=(0, .6), method="bounded", options={"xatol": 1e-12})
    end = brentq(lambda t: fun(t)-fun(0), peak.x, .6)
    tc = brentq(fun, .5, .6)
    thermal = dict(lam=1.4, C0=fun(0), T_peak=peak.x, C_peak=-peak.fun, back_to_C0=end,
                   gap=.4, C_at_T_0_5=fun(.5), T_c=tc, T_c_H=2*tc, T_c_grid=tc/1.4,
                   prior=prior["thermal_entanglement"])
    return roots, thermal


def spectrum_check():
    # Independent adaptive integrals, determinants and 4x4 spin-flip eigenvalues.
    checks = []
    for lam, gamma, t in [(.8, 1, 0), (1, 1, 0), (2, .25, 0), (1.4, 1, .2), (.75, 1, .45)]:
        for r in [1, 2]:
            m, x, y, z = old.ising_correlations(lam, r, 1/t if t else np.inf, gamma)
            rho = (np.eye(4)+np.diag([2*m, 0., 0., -2*m])+x*np.kron(old.SX, old.SX)
                   +y*np.kron(old.SY, old.SY)+z*np.kron(old.SZ, old.SZ))/4
            ref = old.wootters_concurrence(rho)
            c = corr(lam, r, gamma, t)
            checks.append(dict(lam=lam, gamma=gamma, temp=t, r=r, matrix=ref, C=c, diff=c-ref))
    return checks


def summarize(lines, grid, window, distances, roots, thermal, checks):
    figures = {}
    for key in ("1", "1b", "2", "3"):
        subset = [d for d in lines if d["fig"] == key]
        figures[key] = compare(subset, "dy", 10.8 if key == "1b" else 6)
    for fig in range(4, 8):
        subset = [d for d in grid if d["fig"] == fig]
        figures[str(fig)] = compare(subset, "dy")
        if fig >= 6:
            for name in ("h", "lam", "20", "grid"):
                figures[f"{fig}_{name}"] = compare(subset, "dy_"+name)
    peak = minimize_scalar(lambda l: -corr(l, 1), bounds=(.6, .95), method="bounded", options={"xatol": 1e-12})
    peak2 = minimize_scalar(lambda l: -corr(l, 2), bounds=(.05, 4), method="bounded", options={"xatol": 1e-11})
    c1, c2 = corr(1, 1), corr(1, 2)
    def eof(c):
        return old.binary_entropy((1+np.sqrt(1-c*c))/2)
    s_peak = max((d for d in lines if d["fig"] == "1b"), key=lambda d: d["computed"])
    nnn = max((d for d in lines if d["fig"] == "3"), key=lambda d: d["computed"])
    critical = dict(S=s_peak["computed"], S_peak_lambda=s_peak["lam"], C1=c1, C2=c2,
                    C1_diff=c1-.1946, C2_diff=c2-.0044, E1=eof(c1), E2=eof(c2),
                    C1_peak=-peak.fun, C1_peak_lambda=peak.x, C2_grid_peak_lambda=nnn["lam"],
                    C2_optimizer_lambda=peak2.x, C2_optimizer=-peak2.fun)
    accuracy = max(max(d["integration_diff"], d.get("grid_integration_diff", 0.)) for d in grid)
    matrix = max(abs(d["diff"]) for d in checks)
    least = min(min(d["min_eigen"], d.get("inferred_min_eigen", 1.)) for d in grid)
    farther = max(d["C"] for d in distances if d["gamma"] == 1 and d["r"] > 2)
    tests = dict(
        original=all(figures[k]["passed"] == figures[k]["points"] for k in ("1","1b","2","3","4","5","6","7")),
        zero_T=all(figures[k]["passed"] == figures[k]["points"] for k in ("1","1b","2","3","4","5")),
        inferred_T=all(figures[k]["passed"] == 600 for k in ("6_grid","7_grid")),
        state=least >= -1e-9 and max(accuracy, matrix) < 1e-9,
        entropy=s_peak["lam"] == 1 and abs(s_peak["computed"]-old.binary_entropy(.5+1/np.pi)) < 1e-9,
        critical=max(abs(c1-.1946), abs(c2-.0044)) <= .00005 and peak.x < 1 and -peak.fun > c1
                 and abs(peak2.x-1) < .01 and abs(-peak2.fun-c2) < 1e-9
                 and nnn["lam"] == 1 and all(max(d["delta_C2"], d["delta_S"]) < 0 for d in window),
        range_Ising=farther < 1e-9,
        near_XX=all(d["C"] > 0 for d in distances if d["gamma"] == 0 and d["lam"] == 1.0001),
        thermal=thermal["C_peak"] > thermal["C0"] and thermal["C_at_T_0_5"] > 0
                and all(d["below"] > 0 > d["above"] for d in roots))
    thermal["at_tenths"] = [corr(1.4, 1, 1, i/10) for i in range(7)]
    return dict(paper_reproduced=all(v for k, v in tests.items() if k != "original"),
                inferred_settings="T_eff=lambda*Tmax*(j-1)/19, post hoc, authors have not confirmed",
                tests={k: bool(v) for k, v in tests.items()}, figures=figures, critical=critical,
                thermal=thermal, max_quadrature_diff=accuracy, max_matrix_diff=matrix, min_eigen=least,
                literal_nonphysical=sum(int(d["literal_min_eigen"] < -1e-9) for d in grid),
                max_Ising_C_beyond_two=farther)

def plot(folder, lines, grid):
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(3, 4, figsize=(13, 8.5), layout="constrained")
    for ax, key, title in zip(axs[0], ["1", "1b", "2", "3"],
                              ["1   Mixed limit", "1   Broken symmetry", "2   Nearest", "3   Next-nearest"]):
        sub = [d for d in lines if d["fig"] == key]
        x = [d["lam"] for d in sub]
        ax.plot(x, [d["computed"] for d in sub], color="#127664", label="Calculation")
        step = 8 if key == "1b" else 1
        ax.scatter(x[::step], [d["paper"] for d in sub[::step]], s=9, lw=.65,
                   facecolors="none", edgecolors="#a14926", label="EPS samples")
        ax.axvline(1, color="0.5", ls=":", lw=.8)
        ax.set(xlabel="λ", ylabel="S (bits)" if key[0] == "1" else "C", title=title)
    axs[0, 0].legend(fontsize=8)
    for j, (f, top) in enumerate([(4, .4), (5, .2), (6, .3), (7, .005)]):
        sub = [d for d in grid if d["fig"] == f]
        x = [d["lam"] for d in sub[::20]]
        y = [d["gamma" if f < 6 else "temp"] for d in sub[:20]]
        for i, name in enumerate(["paper", "computed" if f < 6 else "inferred"]):
            ax = axs[i+1, j]
            z = np.array([d[name] for d in sub]).reshape(30, 20).T
            m = ax.pcolormesh(x, y, z, vmin=0, vmax=top, cmap="viridis", shading="nearest")
            title = "EPS" if i == 0 else "Calculation" if f < 6 else "Inferred temperature"
            ax.set(xlabel="λ", ylabel="γ" if f < 6 else "T (plot axis)", title=f"{f}   {title}")
            fig.colorbar(m, ax=ax, shrink=.84, label="C")
    fig.savefig(folder/"comparison.png", dpi=135)
    plt.close(fig)


def run(output, source=None, draw=False):
    folder = output.parent
    folder.mkdir(parents=True, exist_ok=True)
    v = extract(source) if source else json.loads((BASE/"vertices.json").read_text())
    (folder/"vertices.json").write_text(json.dumps(v, separators=(",", ":"))+"\n")
    lines, grid = line_rows(v), surfaces(v)
    rescale(grid)
    window, distances = critical_window(), distance_scan()
    roots, thermal = temperature()
    checks = spectrum_check()
    for name, rows in [("lines", lines), ("surfaces", grid), ("critical", window),
                       ("distance", distances), ("roots", roots), ("spectrum", checks)]:
        with (folder/(name+".csv")).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[-1]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    metrics = summarize(lines, grid, window, distances, roots, thermal, checks)
    output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")
    if draw:
        plot(folder, lines, grid)
    return metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, help="directory containing fig1.eps to fig7.eps")
    ap.add_argument("--output", type=Path, default=BASE/"metrics.json")
    ap.add_argument("--plot", action="store_true")
    args = ap.parse_args()
    print(json.dumps(run(args.output, args.source, args.plot), indent=2))
