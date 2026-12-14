"""Compare the input-output calculation to Fig. 3 of PRA 72, 032333."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

if __package__:
    from . import neutral_static as fixed, neutral_motion as motion, neutral_figure as fig
else:
    import neutral_static as fixed, neutral_motion as motion, neutral_figure as fig

STEPS = (.025, .0125)
MODELS = {"printed": 1., "half": .5}
BRANCHES = {"c8": 0, "c9": 1, "c10": 1, "c11": 2, "c12": None}


def shape_estimate(ref):
    """Use Fig. 3A alone, without the cavity solver or Fig. 3B values."""
    traces = []
    for key in ("c12", "c8"):
        x, y, _ = np.array(list(fig.calibrate("A", ref["A", key]))).T
        # EPS coordinates can repeat or backtrack after rounding.
        grid, labels = np.unique(x, return_inverse=True)
        traces.append((grid, np.bincount(labels, weights=y)/np.bincount(labels)))
    grid = np.union1d(traces[0][0], traces[1][0])
    grid = grid[(grid >= max(x[0] for x, _ in traces)) &
                (grid <= min(x[-1] for x, _ in traces))]
    f, r = (np.interp(grid, x, y) for x, y in traces)

    def inner(u, v):
        # Simpson integration is exact for products of piecewise linear traces.
        ends = u*v
        mid = (u[1:]+u[:-1])*(v[1:]+v[:-1])
        return float(np.sum(np.diff(grid)*(ends[1:]+mid+ends[:-1]))/6)

    overlap = inner(f, r)/np.sqrt(inner(f, f)*inner(r, r))
    return dict(nodes=len(grid), absolute_overlap=float(overlap),
                ideal_other_branches={str(n): float((1-(1-overlap)/2**n)**2)
                                      for n in range(2, 6)})


def wave(panel, key, coords, a, dt):
    """Return shape comparisons without adjusting time or fitting a scale."""
    n = BRANCHES[key]
    b = fixed.branch(n or 0, 3, 210, a, dt)
    t = np.array(b["t"])
    y = np.abs(b["incident" if n is None else "reflected"])
    x, orig, tol = np.array(list(fig.calibrate(panel, coords))).T
    left, right, _, _, xmin, xmax, *_ = fig.AXES[panel]
    half = .5*(xmax-xmin)/(right-left)
    raw = np.interp(x, t, y)
    # Peak-normalised shapes. Propagate a half-unit rounding of the x axis.
    dx = np.maximum(abs(np.interp(x-half, t, y)-raw), abs(np.interp(x+half, t, y)-raw))
    allowed = tol/orig.max() + dx/y.max()
    info = dict(figure_peak=float(orig.max()), continuous_peak=float(y.max()),
                figure_t=float(x[orig == orig.max()].mean()), model_t=float(t[y.argmax()]),
                figure_integral=float(np.trapz(orig**2, x)),
                model_integral=float(np.trapz(y**2, t)),
                max_shape_gap_to_input=float(max(abs(y/y.max()-np.array(b["incident"])/max(b["incident"])))))
    return list(zip(x, orig/orig.max(), raw/y.max(), allowed, orig, raw)), info


def compute(ref, a, dt):
    """Keep empirical, static, and moving-ensemble observables separate."""
    dynamic = motion.simulate(a, dt)
    curves, waves, sweep, bounds = {}, {}, [], {}
    energy = max(v["balance"] for v in dynamic.values())
    agreement = 0.
    for T in (100, 210):
        empty = fixed.branch(0, 3, T, a, dt)
        for n in range(2, 6):
            # Even a unit overlap in every other branch cannot exceed this F.
            bounds[T, n] = (1 - (1+empty["overlap"])/2**n)**2
            for j in range(17):
                g = 2+j/4
                v = fixed.gate(n, g, T, a, dt)
                energy = max(energy, abs(v["balance"]))
                sweep.append(dict(T=T, N=n, g=g, fidelity=v["fidelity"]))
                if T == 210 and g == 3:
                    agreement = max(agreement, abs(v["loss"]-dynamic[n]["static"]))
    for (panel, key), pts in ref.items():
        if panel == "A":
            curves[panel, key], waves[key] = wave(panel, key, pts, a, dt)
            continue
        rows = []
        for x, paper, tol in fig.calibrate(panel, pts):
            if panel == "B":
                value = next(r["fidelity"] for r in sweep if r["T"] == int(key)
                             and r["N"] == x and r["g"] == 3)
            if panel == "C":
                empirical = key == "empirical"
                v = fixed.gate(4 if empirical else int(key), x, 210, a, dt)
                energy = max(energy, abs(v["balance"]))
                value = v["empirical" if empirical else "loss"]
            if panel == "D":
                value = float(np.mean(dynamic[int(x)][key]))
            rows.append((x, paper, value, tol, "", ""))
        curves[panel, key] = rows
    return curves, waves, sweep, bounds, dynamic, energy, agreement


def compare(ref, model, a):
    curves, waves, scan, bounds, dynamic, energy, agreement = compute(ref, a, STEPS[1])
    rough, _, scan0, _, dynamic0, energy0, agreement0 = compute(ref, a, STEPS[0])
    delta = max(abs(r["fidelity"]-s["fidelity"]) for r, s in zip(scan, scan0))
    results, groups, samples, spans = [], {}, [], {}
    for (panel, key), points in curves.items():
        rows = []
        for (x, paper, value, tol, raw, amp), r in zip(points, rough[panel, key]):
            delta = max(delta, abs(value-r[2]))
            rows.append(dict(model=model, panel=panel, curve=key, x=x, paper=paper,
                             value=value, difference=value-paper, tolerance=tol,
                             passed=bool(abs(value-paper) <= tol), paper_amplitude=raw,
                             model_amplitude=amp, upper_F=bounds.get((int(key), x), "")
                             if panel == "B" else ""))
        groups[panel+"_"+key] = dict(points=len(rows), passed=sum(r["passed"] for r in rows),
                                      max_error=float(max(abs(r["difference"]) for r in rows)))
        results.extend(rows)
    ensemble = {}
    for n, r in dynamic.items():
        y = r["moving"]
        delta = max(delta, max(abs(v-w) for v, w in zip(y, dynamic0[n]["moving"])))
        samples.extend(dict(model=model, N=n, draw=j, loss=v) for j, v in enumerate(y))
        ensemble[n] = dict(mean=float(np.mean(y)), minimum=min(y), maximum=max(y),
                           sem=float(np.std(y, ddof=1)/np.sqrt(len(y))))
        for T in (100, 210):
            f = [z["fidelity"] for z in scan if z["T"] == T and z["N"] == n]
            spans[f"T{T}_N{n}"] = max(f)-min(f)
    checks = dict(max_step_change=float(delta), max_balance=max(energy, energy0),
                  max_static_disagreement=max(agreement, agreement0))
    if not all(v < 1e-6 for v in checks.values()):
        raise ArithmeticError(checks)
    summary = dict(a=a, comparisons=groups, pulse=waves, motion=ensemble, diagnostics=checks,
                   fidelity_range=spans, ranges_below_1e_4=sum(v < 1e-4 for v in spans.values()),
                   above_upper_bound=sum(r["paper"]-r["tolerance"] > r["upper_F"]
                                         for r in results if r["panel"] == "B"))
    return summary, results, [dict(model=model, **r) for r in scan], samples


def draw(path, results):
    figobj, axs = plt.subplots(2, 2, figsize=(11, 7.8))
    specs = [("A", "Pulse shape", ["c12", "c8"], ["input", "00"], "Time  κt", "|f| / peak"),
             ("B", "Gate fidelity", ["100", "210"], ["100", "210"], "Atoms  N", "F"),
             ("C", "Spontaneous loss", ["2", "3", "4", "empirical"],
              ["2", "3", "4", "N=4 empirical"], "Coupling  g / κ", "Loss probability"),
             ("D", "Coupling variation", ["static", "moving"], ["fixed", "moving"],
              "Atoms  N", "Loss probability")]
    for ax, (p, title, keys, labels, xlab, ylab) in zip(axs.flat, specs):
        for i, (k, lab) in enumerate(zip(keys, labels)):
            color = ["#16578c", "#c34623", "#078572", "#695784"][i]
            for model, style in zip(MODELS, ("-", "--")):
                if model == "half" and (p in "AB" or k == "empirical"):
                    continue  # A input & 00 are identical, B indistinguishable at plot scale.
                selected = [r for r in results if (r["panel"], r["curve"], r["model"]) == (p, k, model)]
                x = [r["x"] for r in selected]
                ax.plot(x, [r["value"] for r in selected], style, c=color, lw=1.8,
                        label=lab if model == "printed" else None)
                if model == "printed":
                    ax.plot(x, [r["paper"] for r in selected], "o", mec=color, mfc="white",
                            ms=4.5, markevery=36 if p == "A" else 1)
        ax.set(title="", xlabel=xlab, ylabel=ylab)
        ax.set_title(f"{p}   {title}", loc="left", weight="bold")
        if p in "BD":
            ax.set_xticks(range(2, 6))
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", alpha=.2)
        ax.legend(title={"C":"Atoms", "B":"κT"}.get(p), frameon=False, fontsize=9)
    figobj.suptitle("Cavity-assisted gates   /   Duan, Wang & Kimble (2005)   •   Fig. 3", weight="bold", y=.98)
    figobj.text(.5, .927, "Circles: paper     Solid: printed decay or empirical formula     Dashed: half decay (C, D)",
                ha="center")
    figobj.tight_layout(rect=(0, 0, 1, .91), h_pad=2.2, w_pad=2.4)
    figobj.savefig(path, dpi=160)
    plt.close(figobj)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="arXiv:quant-ph/0505054v1 source tarball")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(exist_ok=True, parents=True)
    ref = fig.reference(args.source)
    metrics = dict(paper="doi:10.1103/PhysRevA.72.032333", paper_reproduced=False,
                   eps_sha256=fig.EPS_SHA, steps=STEPS, seed=505054, draws=32,
                   estimate_from_A=shape_estimate(ref))
    rows, scan, samples = [], [], []
    for model, a in MODELS.items():
        metrics[model], rr, ss, mm = compare(ref, model, a)
        rows.extend(rr)
        scan.extend(ss)
        samples.extend(mm)
    fig.save_csv(out/"reference.csv", [dict(panel=p, curve=k, u=u, v=v)
                                       for (p, k), pts in ref.items() for u, v in pts])
    fig.save_csv(out/"curves.csv", rows)
    fig.save_csv(out/"sensitivity.csv", scan)
    fig.save_csv(out/"motion.csv", samples)
    draw(out/"comparison.png", rows)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
