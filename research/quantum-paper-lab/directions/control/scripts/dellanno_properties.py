"""Dell'Anno et al. (0706.3701v1), unit-gain teleportation and pure resources."""
import argparse
import csv
import json
import re
from pathlib import Path

import numpy as np
from numpy.polynomial.hermite import hermgauss
from scipy.optimize import brentq, minimize_scalar
from scipy.special import entr

import dellanno_nongaussian_teleportation as old

BASE = old.ROOT / "results/dellanno-properties-20261226"
INPUTS = ("coherent", "squeezed", "fock1", "photon_added_coherent", "squeezed_fock")
REFS = ("gaussian", "squeezed_number", "photon_added", "photon_subtracted")
ADDED, SUB = REFS[-2:]
OPT = ("coherent_opt", "fock1_opt")
FILES = ("vonNeumann", "vonNeumSBell", "FidelityGaussIn", "FidelityNonGaussIn1",
         "FidelityNonGaussIn2", "Fidsqsuperpospi4", "OptimalFid", "DeltaFidelityPercent",
         "vonNeumSBoptCF", "nonGaussMeasure", "OverlapTWBRes")
# Mathematica draws the lower plot first. Within panels use the line styles in captions.
PANELS = (
    (("1", (REFS[0], REFS[1], ADDED, SUB)),), (("2II", tuple(f"{i/5:.1f}" for i in range(6))),),
    (("3II", REFS), ("3I", REFS)), (("4II", REFS), ("4I", REFS)), (("5", REFS),),
    (("6", INPUTS),), (("7", INPUTS),), (("8II", INPUTS), ("8I", INPUTS)),
    (("9", (SUB, *OPT)),), (("10II", (*OPT, SUB, ADDED)), ("10I", ("bell",))),
    (("11", (REFS[1], ADDED, SUB, *OPT)),))
TOL = 1e-3


def extract(source):
    result = {}
    for name, panels in zip(FILES, PANELS):
        data = (source / (name + ".eps")).read_text("latin1")
        parts = [s for s in data.split("% Scaling calculations\n")[1:]
                 if "\n.5 Mabswid\n" in s and "Metetra" not in s]
        assert len(parts) == len(panels), name
        for section, (fig, names) in zip(parts, panels):
            scale = list(map(float, section.splitlines()[0].split()[:4]))
            body = section.split("\n.5 Mabswid\n")[1].replace("Mistroke\n", "")
            paths = re.findall(r"^([\d.e+-]+ [\d.e+-]+ m\n(?:[\d.e+-]+ [\d.e+-]+ L\n){10,})", body, re.M)
            assert len(paths) == len(names), (fig, len(paths))
            paths = [np.array([line.split()[:2] for line in path.splitlines()], float) for path in paths]
            assert all(np.all(np.diff(p[:, 0]) > 0) for p in paths)
            result[fig] = dict(scale=scale, series={k: p.tolist() for k, p in zip(names, paths)})
    return result


# Eq. (9). Absorb the entire Gaussian into the weight before integrating.
# A degree-8 polynomial remains, so 5 nodes per dimension suffice.
X, W = hermgauss(5)
WX = np.outer(W, W) / np.pi


def matrix(inp, r):
    q = np.exp(-2*np.asarray(r))[..., None, None]
    s = 0.8 if inp in ("squeezed", "squeezed_fock") else 0.
    a, b = np.exp(-2*s), np.exp(2*s)
    x2, y2 = X[:, None]**2 / (q+a), X**2 / (q+b)
    z = q*(x2+y2)
    kernel = WX / np.sqrt((q+a)*(q+b))
    if inp in ("fock1", "squeezed_fock"):
        kernel *= (1-a*x2-b*y2)**2
    elif inp == "photon_added_coherent":
        kernel *= ((1.09-x2-y2)**2 + 0.36*y2) / 1.09**2
    elif inp not in INPUTS:
        raise ValueError(inp)
    return tuple(np.sum(kernel*p, axis=(-1, -2)) for p in (1, z, (1-z)**2))


def optimal(m):
    a, b, c = m
    return np.arctan2(2*b, a-c)/2, (a+c+np.hypot(a-c, 2*b))/2


def fixed(m, d):
    a, b, c = m
    return a*np.cos(d)**2 + b*np.sin(2*d) + c*np.sin(d)**2


def angle(kind, r):
    if kind in OPT:
        return optimal(matrix(kind[:-4], r))[0]
    sub = np.arctan(np.tanh(r))
    return {SUB: sub, ADDED: np.pi/2-sub, REFS[0]: np.zeros_like(sub), REFS[1]: np.full_like(sub, np.pi/2)}[kind]


def probabilities(r, d, cutoff=160):
    """Squared Schmidt amplitudes for S(-r)(cos d |00> + sin d |11>)."""
    t, c, s = (x[..., None] for x in np.broadcast_arrays(np.tanh(r), np.cos(d), np.sin(d)))
    n = np.arange(cutoff)
    v = (c-s*t)*t**n + s*(1-t*t)*n*t**np.maximum(0, n-1)
    return (1-t*t)*v*v


def entropy(r, d, cutoff=160):
    return np.sum(entr(probabilities(r, d, cutoff)), axis=-1)/np.log(2)


def non_gaussian(d):
    """Eq. (28), undo common squeezing and diagonalize the reference covariance."""
    a, b = 0.5+np.sin(d)**2, np.sin(2*d)/2
    nu = np.sqrt(a*a-b*b)
    u = 0.5*np.arctanh(b/a)
    ratio = (nu-0.5)/(nu+0.5)
    p = probabilities(-u, d, 48)
    overlap = np.sum(p * (1-ratio[..., None])**2 * ratio[..., None]**(2*np.arange(48)), axis=-1)
    return (1+1/(4*nu**2))/2 - overlap


def affinity(d):
    # t = tanh(s-r), positive coefficients in all five series of Fig. 11.
    c, h = np.cos(d), np.sin(d)
    t = 2*h/(c+np.sqrt(c*c+8*h*h))
    return (1-t*t)*(c+h*t)**2


def compute(fig, key, x):
    if fig == "2II":
        return entropy(float(key), x)
    if fig == "10I":
        return non_gaussian(x)
    if fig in ("1", "9", "10II", "11"):
        d = angle(key, x)
        if fig == "10II":
            return non_gaussian(d)
        if fig == "11":
            return affinity(d)
        return entropy(x, d)
    if fig in ("6", "7", "8I", "8II"):
        m = matrix(key, x)
        best = optimal(m)[1]
        if fig == "6":
            return fixed(m, np.pi/4)
        if fig == "7":
            return best
        return best/fixed(m, 0 if fig == "8I" else angle(SUB, x))-1
    idx = ("3I", "3II", "4I", "4II", "5").index(fig)
    return fixed(matrix(INPUTS[idx], x), angle(key, x))


def compare(vertices):
    rows, metrics = [], {}
    for fig, panel in vertices.items():
        x0, dx, y0, dy = panel["scale"]
        for key, pts in panel["series"].items():
            sx, sy = np.transpose(pts)
            x, y = (sx-x0)/dx, (sy-y0)/dy
            calc = compute(fig, key, x)
            err = calc-y
            metrics[f"{fig}/{key}"] = dict(n=len(x), passed=int(np.sum(abs(err) <= TOL)),
                                           max_error=float(max(abs(err))))
            if fig in ("8I", "8II"):
                m = matrix(key, x)
                baseline = fixed(m, 0 if fig == "8I" else angle(SUB, x))
                metrics[f"{fig}/{key}"]["caption_passed"] = int(sum(abs(calc*baseline-y) <= TOL))
            for t, target, val, diff in zip(x, y, calc, err):
                rows.append(dict(panel=fig, series=key, x=t, paper=target, computed=val,
                                 difference=diff, passed=bool(abs(diff) <= TOL)))
    return rows, metrics


def scan():
    r = np.arange(601)/200
    points, detail, gains = [], [], {}
    for inp in INPUTS:
        m = matrix(inp, r)
        delta, best = optimal(m)
        g, n, add, sub = [fixed(m, angle(k, r)) for k in REFS]
        balanced = fixed(m, np.pi/4)
        def gap(t):
            return optimal(matrix(inp, t))[0]-angle(SUB, t)

        root = brentq(gap, 0., 1.)
        assert np.count_nonzero(np.diff(np.signbit(delta-angle(SUB, r)))) == 1
        after = r > root
        j = int(np.argmax(best/g-1))
        h = int(np.argmax((best/sub-1)*after))
        gains[inp] = dict(equal_r=root, equality_gap=gap(root), peak_r=r[j], peak=best[j]/g[j]-1,
                          revival_r=r[h], revival=best[h]/sub[h]-1, min_opt_margin=min(best-sub),
                          balanced_losses=int(sum(balanced < sub-1e-9)),
                          added_beats_gaussian=int(sum(add > g+1e-9)),
                          sub_best=int(sum(sub >= np.maximum.reduce([g, add, n])-1e-9)),
                          number_worst=int(sum(n <= np.minimum.reduce([g, add, sub])+1e-9)))
        columns = (r, g, n, add, sub, balanced, delta, best, best/g-1, best/sub-1, best-g, best-sub)
        fields = "r gaussian number added subtracted balanced delta best gain_g gain_sub diff_g diff_sub"
        points.extend(dict(input=inp, **dict(zip(fields.split(), row))) for row in zip(*columns))
    for k in (*REFS, *OPT):
        d = np.broadcast_to(angle(k, r), r.shape)
        # The entropy panels end at r=1, the affinity panels at r=3.
        ent = list(entropy(r[:201], d[:201]))+[None]*400
        for t, a, e, ng, f in zip(r, d, ent, non_gaussian(d), affinity(d)):
            detail.append(dict(resource=k, r=t, delta=a, bits=e, d_ng=ng, affinity=f))
    return points, detail, gains


def diagnostics():
    r = np.arange(201)/200
    sub = angle(SUB, r)
    crossing = brentq(lambda t: entropy(t, np.pi/2)-entropy(t, angle(SUB, t)), .9, 1)
    d = np.linspace(0, np.pi/2, 301)
    numerical = [minimize_scalar(lambda t: -(1-t*t)*(np.cos(a)+t*np.sin(a))**2,
                                 bounds=(0, 1), method="bounded", options={"xatol": 1e-13})
                 for a in d]
    assert all(item.success for item in numerical)
    # Supplement: check dominance only on the common plotted entropy range.
    def properties(name):
        delta = angle(name, r)
        return np.column_stack([entropy(r, delta), non_gaussian(delta), affinity(delta)])

    dominated = {}
    for name in OPT:
        margins = np.array([properties(ref)-properties(name) for ref in REFS])
        mask = np.all(margins >= -1e-9, axis=2) & np.any(margins > 1e-9, axis=2)
        dominated[name] = int(np.count_nonzero(mask.any(axis=0)))
    return dict(
        dominated_by_any_reference=dominated,
        number_entropy_crossing=crossing,
        normalization_error=max(abs(probabilities(r, a).sum(-1)-1).max()
                                for a in [sub, np.pi/2, np.pi/2-sub, *[angle(k, r) for k in OPT]]),
        entropy_error=max(abs(entropy(r, sub)-entropy(r, np.pi/2-sub))),
        affinity_error=max(abs(affinity(d)+np.array([item.fun for item in numerical]))),
        d_ng_max=max(non_gaussian(d)), d_ng_peak_angle=d[np.argmax(non_gaussian(d))],
        limit_opt=[float(f(np.pi/8)) for f in (non_gaussian, affinity)],
        limit_added_sub=[float(f(np.pi/4)) for f in (non_gaussian, affinity)],
        angle_error=max(abs(angle(k, r)-np.array([f(t) for t in r])).max()
                        for k, f in zip(OPT, (old.delta_opt_coherent, old.delta_opt_fock))),
        legacy_gh64_error=max(abs(old.fidelity(k, i, t)-fixed(matrix(i, t), angle(k, t)))
                              for i in INPUTS for k in REFS for t in np.linspace(0, 3, 31)))


def plot_curves(out, rows):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 3, figsize=(13.6, 7.8), layout="constrained")
    for ax, panel, title, limit in zip(
            axes.flat, ("5", "8I", "8II", "9", "10II", "11"),
            ("5   Squeezed single photon", "8 I   Gain over twin beam", "8 II   Gain over subtraction",
             "9   Entropy (bits)", "10 II   Non-Gaussianity", "11   Vacuum affinity"), (3, 3, 3, 1, 3, 3)):
        grid = np.linspace(0, limit, 601)
        for key in dict.fromkeys(row["series"] for row in rows if row["panel"] == panel):
            x, y = np.transpose([(row["x"], row["paper"]) for row in rows
                                 if row["panel"] == panel and row["series"] == key])
            label = key.replace("_", " ").replace("photon added coherent", "added coherent")
            line, = ax.plot(grid, compute(panel, key, grid), lw=1.5, label=label)
            step = max(1, len(x)//25)
            ax.plot(x[::step], y[::step], "o", ms=3, mfc="white", color=line.get_color())
        ax.set(title=title, xlabel="Squeezing r")
        ax.grid(alpha=.18)
        ax.legend(fontsize=8, frameon=False)
    fig.suptitle("Dell'Anno et al. (2007)    /    Lines: calculation     Circles: sampled EPS vertices")
    fig.savefig(out / "properties.png", dpi=145)
    plt.close(fig)


def run(output, source=None, plot=False):
    out = output.parent
    out.mkdir(parents=True, exist_ok=True)
    if source:
        v = extract(source)
        (out / "vertices.json").write_text(json.dumps(v, separators=(",", ":"))+"\n")
    else:
        v = json.loads((BASE / "vertices.json").read_text())
    rows, stats = compare(v)
    grid, resources, gains = scan()
    checks = diagnostics()
    for name, data in [("curves", rows), ("grid", grid), ("resources", resources)]:
        with (out / (name+".csv")).open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=data[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(data)
    # Some distinct physical comparisons use exactly the same plotted coordinates.
    paths = {(panel, tuple(data["scale"]), tuple(map(tuple, pts)))
             for panel, data in v.items() for pts in data["series"].values()}
    across = {(scale, pts) for _, scale, pts in paths}
    summary = dict(points=len(rows), passed=sum(s["passed"] for s in stats.values()),
                   drawn_paths=len(stats), paths_within_panels=len(paths),
                   records_within_panels=sum(len(pts) for _, _, pts in paths),
                   paths_across_panels=len(across), records_across_panels=sum(len(pts) for _, pts in across),
                   gains=gains, diagnostics=checks, curves=stats)
    output.write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n")
    if plot:
        plot_curves(out, rows)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="directory containing the v1 EPS files")
    parser.add_argument("--output", type=Path, default=BASE / "metrics.json")
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    run(args.output, args.source, args.plot)
