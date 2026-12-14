"""Compare independently generated arrays against the data used to draw arXiv:2504.17014v2."""
import argparse
from contextlib import chdir, contextmanager, redirect_stdout
import csv
import gzip
import json
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile
from unittest.mock import patch

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PathCollection
from matplotlib.container import BarContainer
import numpy as np


def fresh_file(run, ref, priority=()):
    matches = sorted(p for p in run.glob("*/" + ref.name) if "caption" not in p.parent.name)
    for key in priority:
        for p in matches:
            if p.parent.name.startswith(key):
                return p
    if not matches:
        raise FileNotFoundError(ref.name)
    return matches[0]


@contextmanager
def table(path, fields):
    with gzip.open(path, "wt", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(fields.split())
        yield writer.writerow


def stats(a, b):
    assert np.shape(a) == np.shape(b)
    a, b = np.asarray(a), np.asarray(b)
    both = np.isfinite(a) & np.isfinite(b)
    return dict(count=a.size, finite=int(both.sum()),
                mask_mismatch=int(np.count_nonzero(np.isfinite(a) != np.isfinite(b))),
                max_abs=float(np.max(abs(b[both]-a[both]))) if both.any() else None)


def plotted(script, cwd):
    figures = {}

    def collect(file, **kwargs):
        series = {}
        for index, ax in enumerate(plt.gcf().axes):
            panel = next((t.get_text() for t in ax.texts if re.fullmatch(r"\([a-z]\)", t.get_text())), "")
            ylabel = ax.get_ylabel()
            items = [(line.get_label(), line.get_xdata(), line.get_ydata()) for line in ax.lines
                     if line.get_transform() == ax.transData]
            for dots in ax.collections:
                if isinstance(dots, PathCollection):
                    x, y = dots.get_offsets().T
                    items.append((dots.get_label(), x, y))
            for bars in ax.containers:
                if isinstance(bars, BarContainer):
                    items.append((bars.get_label(), [r.get_x()+r.get_width()/2 for r in bars],
                                  [r.get_height() for r in bars]))
            for seq, (label, x, y) in enumerate(items):
                series[index, panel, ylabel, seq, label] = (np.asarray(x, float), np.asarray(y, float),
                                                            ax.get_xlim(), ax.get_ylim())
        figures[Path(file).stem] = series

    with chdir(cwd), patch.object(plt, "savefig", collect), patch.object(plt, "show"), open(os.devnull, "w") as log, redirect_stdout(log):
        runpy.run_path(str(script))
    plt.close("all")
    return figures


def compare_curves(clean, run, out):
    summary = {}
    with table(out/"curves.csv.gz", "figure panel axis ylabel series legend x paper rerun delta delta_periodic in_paper_window") as row:
        for folder in ["Figure5", "Figure6", "Figure7", "Figures9and11", "Figure10", "Figure12", "Figure17", "Figure18"]:
            refs = clean/folder
            script = refs/(folder+".py")
            original = plotted(script, refs)
            with tempfile.TemporaryDirectory() as tmp:
                for ref in refs.iterdir():
                    if ref.suffix in [".txt", ".json"] and ref.name != "README.txt":
                        (Path(tmp)/ref.name).symlink_to(fresh_file(run, ref, ("15-",)))
                actual = plotted(script, Path(tmp))
            for fig, series in original.items():
                assert series.keys() == actual[fig].keys()
                records = []
                for key, (x, a, xlimits, ylimits) in series.items():
                    xb, b, _, _ = actual[fig][key]
                    np.testing.assert_allclose(x, xb, atol=1e-13, rtol=1e-14)
                    index, panel, ylab, seq, label = key
                    # S3 is a phase in radians. The archive also uses unlabelled
                    # right-hand axes in Fig. 6, where panel (h) shares this unit.
                    phase = "S_3" in ylab or (fig == "Figure6" and panel == "(h)")
                    delta = b-a
                    measured = np.angle(np.exp(1j*delta)) if phase else delta
                    inside = ((x >= min(xlimits)) & (x <= max(xlimits)) &
                              (a >= min(ylimits)) & (a <= max(ylimits)))
                    for v in zip(x, a, b, delta, measured, inside.astype(int)):
                        row((fig, panel, index, ylab, seq, label, *v))
                    records.append(dict(panel=panel, axis=index, series=seq, ylabel=ylab,
                                        **stats(a, b), max_periodic=float(max(abs(measured))),
                                        max_in_window=float(max(abs(measured[inside]))) if inside.any() else None))
                summary[fig] = records
    return summary


def compare_grids(clean, run, out):
    maps, spectra = {}, {}
    with table(out/"maps.csv.gz", "figure file d0 Vharm0 paper rerun delta") as row:
        for fig, prefix in [(13,"phasediagram_landau"), (14,"phasediagram_gsoverlap")]:
            for ref in sorted((clean/f"Figure{fig}").glob(prefix+"*.txt")):
                other = fresh_file(run, ref, ("ph-",))
                a, b = np.loadtxt(ref), np.loadtxt(other)
                head = lambda p: np.fromstring(p.open().readline().lstrip("# "), sep=" ")
                np.testing.assert_allclose(head(ref), head(other))
                d1,d2,_,v1,v2,_ = head(ref)
                ds, vs = np.linspace(d1,d2,len(a)), np.linspace(v1,v2,a.shape[1])
                for i, j in np.ndindex(a.shape):
                    row((fig, ref.stem, ds[i], vs[j], a[i,j], b[i,j], b[i,j]-a[i,j]))
                maps[ref.stem] = {**stats(a,b), "shape":list(a.shape),
                                  "paper_true":int(a.sum()) if fig == 13 else None}
    with table(out/"spectra.csv.gz", "figure file L rank_within_L metric paper rerun delta") as row:
        for fig in (3,15):
            for ref in sorted((clean/f"Figure{fig}").glob("spectrum*.txt")):
                a = np.loadtxt(ref)
                b = np.loadtxt(fresh_file(run, ref, ("ph-3","3ring","15-")))
                np.testing.assert_array_equal(a[:,0], b[:,0])
                metrics = ["energy", "overlap", "decay_rate"] if a.shape[1]==4 else ["energy","decay_rate"]
                entry = {}
                for k, name in enumerate(metrics, 1):
                    entry[name] = stats(a[:,k],b[:,k])
                    for l in np.unique(a[:,0]):
                        for rank, idx in enumerate(np.flatnonzero(a[:,0]==l)):
                            row((fig, ref.stem, int(l), rank, name, a[idx,k], b[idx,k], b[idx,k]-a[idx,k]))
                spectra[f"{fig}/{ref.stem}"] = entry
    return {"maps":maps,"spectra":spectra}


def drive(path):
    data = json.loads(path.read_text())
    d = float(re.search(r"_d0=([.0-9]+)", path.name)[1])
    two = data["subspace_results"][1]
    x = np.asarray(data["deltas"])*(2*np.pi*d)**3
    return x, np.array(two["states"][0]["overlaps"]), np.array(two["nexc"])


def peaks(clean, run, out):
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    points = {}
    for figid in [9, 12, 17, 18]:
        folder = "Figures9and11" if figid == 9 else f"Figure{figid}"
        for p in sorted((clean/folder).glob("driving*.json")):
            original = drive(p)
            fresh = drive(fresh_file(run,p))
            d = float(re.search(r"_d0=([.0-9]+)", p.name)[1])
            conds = [("paper",original),("rerun",fresh)]
            if figid == 17:
                cap = drive(next(run.glob("17caption-*/driving*.json")))
                conds.append(("caption_V3",cap))
            entry = {}
            for key,(x,y,pop) in conds:
                idx = np.flatnonzero((y[1:-1]>y[:-2]) & (y[1:-1]>y[2:]))[0]+1
                entry[key] = dict(index=int(idx), delta0=x[idx], overlap=y[idx], population=pop[idx],
                                  global_max_overlap=max(y))
            points[f"{figid}/d={d}"] = entry
            if figid != 9:
                color = {12:"tab:blue",17:"tab:orange",18:"tab:green"}[figid]
                for ax, col in zip(axes, (1,2)):
                    ax.plot(original[0], original[col], color=color, label=f"Fig. {figid}   d={d}")
                    ax.plot(fresh[0][::7], fresh[col][::7], ls="", marker="o", ms=3.7, mfc="none", color=color)
                    if figid == 17:
                        ax.plot(cap[0], cap[col], ls="--", color="0.35", lw=1.4, label="Fig. 17 caption   V=3")
    axes[0].set_ylabel("Conditional squared overlap")
    axes[1].set_ylabel("Two-excitation population")
    axes[1].set_yscale("log")
    for ax in axes:
        ax.set_xlabel(r"Scaled detuning $\Delta_0$")
        ax.grid(alpha=.18)
    axes[0].legend(fontsize=8)
    fig.suptitle("24-atom array    |    Lines: author data    Circles: independent rerun",fontsize=12)
    fig.savefig(out/"driven-response.png",dpi=160)
    plt.close(fig)
    return points


def fig2b(clean, run, out):
    source = (clean / "Figure2/Figure2.py").read_text()
    marker = "\nd0=0.3\n"
    assert source.count(marker) == 1
    reference = np.loadtxt(next((clean / "Figure15").glob("spectrum_OBC_d0=0.3000*_Npart=1*")))
    with tempfile.TemporaryDirectory() as tmp, patch.object(sys, "path", [str(run), *sys.path]), \
            patch.object(plt, "savefig"), patch.object(plt, "show"):
        script = Path(tmp) / "Figure2.py"
        values = []
        for spacing in (0.3, 3):
            script.write_text(source.replace(marker, f"\nd0={spacing}\n"))
            result = runpy.run_path(str(script))
            np.testing.assert_array_equal(reference[:, 0], result["Ls_all"])
            values.append(np.column_stack([np.real(result["evals_all"]), result["rates_all"]]))
            plt.close("all")
    with (out / "fig2b.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["L", "rank_within_L", "metric", "paper_array_d0.3", "rerun_d0.3",
                    "delta_d0.3", "caption_rerun_d3", "delta_d3_vs_plotted"])
        for index, l in enumerate(reference[:, 0]):
            for k, metric in enumerate(("energy", "decay_rate")):
                paper = reference[index, k+1]
                a, b = (result[index, k] for result in values)
                w.writerow([int(l), index % 2, metric, paper, a, a-paper, b, b-paper])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("clean","run","out"):
        p.add_argument(key,type=Path)
    args = p.parse_args()
    clean, run, out = (p.resolve() for p in (args.clean,args.run,args.out))
    out.mkdir(parents=True,exist_ok=True)
    fig2b(clean, run, out)
    summary = compare_grids(clean, run, out)
    summary["peaks"] = peaks(clean, run, out)
    summary["curves"] = compare_curves(clean,run,out)
    (out/"comparison.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
