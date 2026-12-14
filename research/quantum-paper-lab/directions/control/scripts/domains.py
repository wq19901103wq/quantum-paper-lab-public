"""PRA 64, 022321 (2001). Compare the original CHSH and teleportation protocols."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

import numpy as np
from scipy.optimize import brentq
from scipy.spatial import cKDTree

import domains_bell as bell
import domains_gain as gain
from opo_spectrum import write_table

SOURCE = "d99474a7fc48c9c8ca47e92b6d9a55fc603f0094d0a6d1675dcd71f58ed91027"
PDF = "78e37d3901cfd6ded6ead781ea21bbed0bed009ed34d732d4224631978ca6ff0"
REFERENCE = Path(__file__).resolve().parents[1]/"results/domains-20261214/reference.csv"
ETA = (.99, .90, .70, .50)
R = (.1, math.log(2)/2, 1., 2.)
PRIOR = (2., .001)
# Physical limits and tick endpoints in native drawing units (y increases downwards).
EPS = {
    "1": (0, 2, .5, 1),
    "2a": (0, .5, .6, 2.2), "2b": (0, .5, 0, 2.5),
    "2c": (0, .5, 0, 2), "2d": (0, .5, 0, 2),
    "3a": (0, 2, 0, 2.5), "3b": (0, .1, 1.985, 2.025),
    "4a": (.5, 1, 0, 2.5), "4b": (.5, .7, 1.85, 2.15),
}
# Fig. 5. x(r=0,5), y(F=.5,upper tick), upper tick value, inclusive raster crop.
RASTER = {
    "5a": (144.5, 856.5, 491.5, 42.5, 1., 47, 496),
    "5b": (145.5, 856.5, 1108.5, 692.5, .9, 665, 1113),
    "5c": (1114.5, 1823.5, 490.5, 41.5, .85, 46, 494),
    "5d": (1115.5, 1826.5, 1108., 668.5, .8, 663, 1113),
}


def axes(panel):
    if panel in EPS:
        x0, x1, y0, y1 = 898, 6254, 4612, 388
        xmin, xmax, ymin, ymax = EPS[panel]
    else:
        x0, x1, y0, y1, ymax, *_ = RASTER[panel]
        xmin, xmax, ymin = 0, 5, .5
    scale = np.array([(x1-x0)/(xmax-xmin), (y1-y0)/(ymax-ymin)])
    return scale, np.array([x0, y0])-scale*[xmin, ymin]


def eps_curves(text):
    """Read only MATLAB's solid polylines, undo reverse-stack relative moves."""
    block = text.split("gs 898 388 5357 4225 MR c np", 1)[1]
    block = re.split(r"\n(?:DA|gr)\b", block, 1)[0]
    curves = []
    for numbers, count in re.findall(r"([-\d\s]+) (\d+) MP stroke", block):
        points = np.fromstring(numbers, dtype=int, sep=" ").reshape(int(count), 2)
        segment = points[::-1].cumsum(axis=0)
        if curves and np.array_equal(curves[-1][0], segment[-1]):
            curves[-1] = np.vstack([segment[:-1], curves[-1]])
        else:
            curves.append(segment)
    if len(curves) != 4:
        raise ValueError(f"Expected four curves, got {len(curves)}")
    return curves


def raster_points(ink, panel):
    x0, _, _, _, _, start, end = RASTER[panel]
    # Fixed gaps between dashed reference lines, avoiding all tick marks.
    for k in range(9):
        for offset in range(48, 65, 2):
            x = round(x0) + 74*k + offset
            ys = start + np.flatnonzero(ink[start:end+1, x])
            runs = np.split(ys, np.where(np.diff(ys) > 1)[0]+1)
            # A broken raster stroke can leave a singleton after a one-pixel hole.
            if len(runs) > 2 and len(runs[-1]) == 1 and runs[-1][0]-runs[-2][-1] == 2:
                runs[-2:] = [np.concatenate(runs[-2:])]
            if not len(ys) or len(runs) > 2:
                raise ValueError(f"Unexpected strokes in {panel} at x={x}: {ys}")
            for i, group in enumerate((runs[0], runs[-1])):
                yield panel, i, x, (group[0]+group[-1])/2, int(len(runs) == 1)


def check_hash(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Unexpected version of {path.name}")


def extract(source, pdf):
    from PIL import Image
    check_hash(source, SOURCE)
    check_hash(pdf, PDF)
    with tarfile.open(source) as tar:
        for panel in EPS:
            text = tar.extractfile(f"figure{panel}.eps").read().decode("latin1")
            for i, curve in enumerate(eps_curves(text)):
                for x, y in curve:
                    yield panel, i, int(x), int(y), 0
    with tempfile.TemporaryDirectory() as tmp:
        prefix = Path(tmp)/"figure"
        subprocess.run(["pdfimages", "-f", "14", "-l", "14", "-png", pdf, prefix], check=True)
        with Image.open(f"{prefix}-000.png") as im:
            ink = np.array(im.convert("L")) < 128
        if ink.shape != (1189, 1846):
            raise ValueError("Unexpected Fig. 5 resolution")
        for panel in RASTER:
            yield from raster_points(ink, panel)


def references(source, pdf, out):
    if source:
        rows = [dict(zip(("panel", "curve", "u", "v", "merged"), row))
                for row in extract(source, pdf)]
        path = out/"reference.csv"
        write_table(path, rows)
    else:
        path = REFERENCE
    check_hash(path, "7a7fe29ddec035907bc21f2176223dae399b1898adfcc96b25b3583aeb79f215")
    groups = {}
    with path.open() as f:
        for row in csv.DictReader(f):
            key = row["panel"], int(row["curve"])
            groups.setdefault(key, []).append([float(row[k]) for k in ("u", "v", "merged")])
    return {key: np.array(points) for key, points in groups.items()}


def conditions(panel, i):
    if panel.startswith("2"):
        return dict(eta=ETA[ord(panel[1])-ord("a")], r=R[i])
    if panel.startswith("5"):
        return dict(eta=ETA[ord(panel[1])-ord("a")], prior_lambda=PRIOR[i])
    return dict(eta=ETA[i])


def simulation(panel, i, n, errors):
    """Sample uniformly in J (Fig. 2) or r. Check analytic values on the full grid."""
    family = panel[0]
    eta = conditions(panel, i)["eta"]
    limit = {"1": 2, "2": .5, "3": EPS.get(panel, [0, 0])[1], "4": 5, "5": 5}
    t = np.linspace(0, limit[family], n)
    r = R[i] if family == "2" else t
    sp, sm = (1-eta+eta*np.exp(s*2*r) for s in (1, -1))

    def compare(key, actual, expected):
        errors[key] = max(errors.get(key, 0), float(np.max(np.abs(actual-expected))))

    x = t
    if family in "14":
        f = np.array([gain.fidelity(v, eta) for v in r])
        compare("F", f, 1/(1+sm))
        if family == "1":
            y = f
        else:
            x = f
    if family in "234":
        a = 1/sp + 1/sm
        if family == "2":
            j = t
            y = np.array([bell.chsh(r, eta, v) for v in j])
        else:
            j = np.log(2/(a*sm))/(4/sm-a)
            optimum, y = np.array([bell.optimize(v, eta) for v in r]).T
            compare("J", optimum, j)
        compare("B", y, (1+2*np.exp(-a*j)-np.exp(-4*j/sm))/(sp*sm))
    if family == "5":
        lam = PRIOR[i]
        optimum, y = np.array([gain.optimize(v, eta, lam) for v in r]).T
        g = (1+lam*(sp-sm)/4)/(1+lam*(2+sp+sm)/4)
        q = 1+g*g+sm*(g+1)**2/2+sp*(g-1)**2/2
        compare("gain", optimum, g)
        compare("mean_F", y, 2*lam/(lam*q+2*(1-g)**2))
        compare("classical", y[0], (1+lam)/(2+lam))
    return t, np.column_stack([x, y])


def project(points, model):
    """Nearest point on a densely sampled, smooth, non-self-intersecting curve."""
    idx = cKDTree(model).query(points)[1]
    left = np.clip(idx[:, None]+[-1, 0], 0, len(model)-2)
    start = model[left]
    step = model[left+1]-start
    weight = ((points[:, None]-start)*step).sum(axis=2)/(step**2).sum(axis=2)
    weight = np.clip(weight, 0, 1)
    foot = start + step*weight[:, :, None]
    d = np.linalg.norm(points[:, None]-foot, axis=2)
    best = np.arange(len(points)), d.argmin(axis=1)
    return d[best], foot[best], (left+weight)[best]


def compare_curves(groups, n):
    errors, curves, plots, rows = {}, {}, {}, []
    for (panel, i), raw in groups.items():
        t, xy = simulation(panel, i, n, errors)
        scale, shift = axes(panel)
        uv = raw[:, :2]
        visible = np.ones(len(uv), dtype=bool)
        if panel in EPS:
            visible = ((uv >= [898, 388]) & (uv <= [6254, 4612])).all(axis=1)
        paper = (uv-shift)/scale
        dist, foot, index = project(uv, xy*scale+shift)
        coarse = project(uv, xy[::2]*scale+shift)[0]
        model = (foot-shift)/scale
        plots[panel, i] = (xy, paper[visible])
        curves[f"{panel}.{i}"] = dict(
            conditions=conditions(panel, i), visible=int(visible.sum()), clipped=int((~visible).sum()),
            merged=int(raw[:, 2].sum()), within=int((visible & (dist <= 3)).sum()),
            max_distance=float(dist[visible].max()),
            grid_effect=float(np.abs(dist-coarse)[visible].max()))
        for k, (x, y) in enumerate(paper):
            mx, my = model[k]
            rows.append(dict(panel=panel, curve=i, visible=int(visible[k]), merged=int(raw[k, 2]),
                             paper_x=x, paper_y=y, parameter=t[-1]*index[k]/(n-1),
                             model_x=mx, model_y=my, dx=mx-x, dy=my-y, distance=dist[k],
                             within=int(dist[k] <= 3) if visible[k] else ""))
    return errors, curves, rows, plots


def landmarks():
    root = brentq(lambda r: bell.optimize(r, .9)[1]-2, .1, 1.)
    f = gain.fidelity(root, .9)
    samples = []
    for eta, r in [(.7, .01), (.9, R[1]), (.9, 1.)]:
        j, b = bell.optimize(r, eta)
        samples.append(dict(eta=eta, r=r, F=gain.fidelity(r, eta), J=j, B=b))
    ideal = gain.fidelity(R[1], 1)
    ok = (abs(f-.66) <= .005 and abs(ideal-2/3) <= 1e-10 and samples[0]["B"] > 2
          and samples[1]["F"] < 2/3 < samples[2]["F"] and samples[1]["B"] > 2 > samples[2]["B"])
    # Footnote 49 concerns the limit r -> 0, not any fixed nonzero r.
    threshold = [dict(r=r, eta=brentq(lambda e: bell.optimize(r, e)[1]-2, .6, .8))
                 for r in (1e-4, 5e-5, 2.5e-5)]
    # Appendix: at fixed prior, more squeezing need not improve the result.
    prior = [dict(r=r, mean_F=gain.optimize(r, .5, 2.)[1]) for r in (0., .5, 5.)]
    rises = all(gain.optimize(.01, e, l)[1] > (1+l)/(2+l) for e in ETA for l in PRIOR)
    ok = ok and rises and prior[1]["mean_F"] > prior[0]["mean_F"] > prior[2]["mean_F"]
    return dict(ideal_F=ideal, r_cross=root, F_cross=f, delta_F=f-.66, examples=samples,
                small_r_threshold=threshold, initial_rise=rises, eta_half_lambda_two=prior, passed=ok)


def evaluate(errors, curves, checks):
    figures = {}
    for family in "12345":
        group = [v for k, v in curves.items() if k.startswith(family)]
        totals = {key: sum(v[key] for v in group) for key in ("visible", "within", "clipped")}
        figures[family] = dict(**totals, curves=len(group),
                               distance_unit="px" if family == "5" else "EPS",
                               max_distance=max(v["max_distance"] for v in group),
                               grid_effect=max(v["grid_effect"] for v in group))
    merged = sum(c["merged"] for c in curves.values())//2
    limits = {k: 1e-7 if k == "gain" else 1e-10
              for k in ("F", "B", "J", "gain", "mean_F", "classical")}
    ok = (checks["passed"] and all(errors[k] <= v for k, v in limits.items())
          and all(s["within"] == s["visible"] == n for s, n in
                  zip(figures.values(), (1600, 8000, 880, 1704, 648))))
    return dict(paper_reproduced=ok, figures=figures, distance_limit=3,
                raster_shared_columns=merged, raster_centers=figures["5"]["visible"]-merged,
                formula_max_error=errors, formula_limits=limits,
                landmarks=checks, curves=curves)


def draw(plots, checks, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    colors = ("#1763a2", "#cb4b29", "#008368", "#8742a0")
    fig = plt.figure(figsize=(14, 11), layout="constrained")
    gs = fig.add_gridspec(4, 4)
    fig.suptitle("Teleportation fidelity and the CHSH bound   |   Braunstein et al. (2001)",
                 fontsize=17, weight="bold", color="#182e40")
    key = fig.add_subplot(gs[0, 1:])
    key.set_axis_off()
    key.set(xlim=(0, 1), ylim=(0, 1))
    key.text(.02, .92, "Lines show simulations. Open circles sample the original curves.",
             weight="bold", color="#182e40", fontsize=12)
    for k, name in enumerate(("Figs. 1, 3, 4     efficiency", "Fig. 2     squeezing", "Fig. 5     prior")):
        y = .73-.14*k
        key.text(.02, y, name)
        for i, v in enumerate((ETA, ("0.1", "ln(2)/2", "1", "2"), PRIOR)[k]):
            x = .32+i*.165
            key.plot([x, x+.04], [y+.018]*2, color=colors[i], lw=2)
            key.text(x+.054, y, f"{v}")
    key.text(.02, .23, f"At 90% efficiency, the nonzero crossing of B = 2 occurs at F = {checks['F_cross']:.6f}.",
             fontsize=12, weight="bold", color="#182e40")
    key.text(.02, .06, "Dashed lines mark classical bounds. The dotted line in Fig. 4 marks F = 2/3.")
    for idx, panel in enumerate(["1", *list(EPS)[1:], *RASTER]):
        ax = fig.add_subplot(gs[0, 0] if not idx else gs[idx+3])
        family = panel[0]
        title = "Fig. "+panel
        if family in "25":
            title += f"    η = {conditions(panel, 0)['eta']:.2f}"
        if family == "5":
            ymax = RASTER[panel][4]
            bounds = (0, 5, .49, ymax+.03)
            levels = [(1+l)/(2+l) for l in PRIOR]
        else:
            bounds = EPS[panel]
            levels = [.5 if family == "1" else 2]
        for v in levels:
            ax.axhline(v, lw=1, ls="--", c="#637381")
        if family == "4":
            ax.axvline(2/3, color="#637381", ls=":", lw=1)
        for i in range(2 if family == "5" else 4):
            model, ref = plots[panel, i]
            ax.plot(*model.T, c=colors[i], lw=1.5)
            ax.plot(*ref[::max(1, len(ref)//26)].T, "o", mec=colors[i],
                    mfc="white", mew=.95, ms=3.4)
        ax.set_title(title, loc="left", weight="bold", fontsize=11)
        ax.set(xlim=bounds[:2], ylim=bounds[2:], xlabel={"2": "J", "4": "F"}.get(family, "r"),
               ylabel={"1": "F", "2": "B", "5": "Mean F"}.get(family, "Max B"))
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=9)
        ax.grid(alpha=.17)
    fig.savefig(path, dpi=165)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="quant-ph/0012001v3 source archive")
    parser.add_argument("--pdf", type=Path, help="published version with Fig. 5")
    parser.add_argument("--output", type=Path, required=True, help="metrics JSON path")
    args = parser.parse_args()
    if bool(args.source) != bool(args.pdf):
        parser.error("--source and --pdf must be provided together")
    folder = args.output.parent
    n = 4001
    groups = references(args.source, args.pdf, folder)
    errors, curves, rows, plots = compare_curves(groups, n)
    checks = landmarks()
    result = evaluate(errors, curves, checks)
    result.update(grid_points=n, source_sha256=SOURCE, pdf_sha256=PDF)
    write_table(folder/"curves.csv", rows)
    draw(plots, checks, folder/"comparison.png")
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    if not result["paper_reproduced"]:
        raise SystemExit("Comparison failed. See metrics JSON.")


if __name__ == "__main__":
    main()
