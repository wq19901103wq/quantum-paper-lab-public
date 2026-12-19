"""Read PRA 62 022309, Figs. 5–7 at two fidelity levels. Keep the original tests separate."""
import argparse
import csv
import hashlib
import json
import math
import subprocess
import tempfile
from fractions import Fraction as Q
from pathlib import Path

from scipy.optimize import brentq

import broadband as model
from broadband_direct import direct
from opo_spectrum import write_table

JOURNAL = "96226815115ea413b244cff0d49a107c76dc8d68015d36456904984399fae5b0"
REFERENCE_SHA = "6d805b576a090278c5ba1c387d561349e3d752e673e99cf17edbacc90eaf400b"
ARCHIVE = Path(__file__).resolve().parents[1] / "results/broadband-journal-20261219/reference.csv"
LEVELS = (51, 55)  # hundredths
PUMPS = model.PUMPS
# Read from the labels, frame edges and peaks, without any computed roots.
VISIBLE = {(5, 51): PUMPS[:2], (6, 51): PUMPS, (7, 51): PUMPS[:4],
           (5, 55): PUMPS, (6, 55): PUMPS[1:], (7, 55): PUMPS}


def spans(line):
    """Closed intervals of consecutive ink pixels."""
    import numpy as np
    edges = np.diff(np.asarray(line, dtype=int), prepend=0, append=0)
    return list(zip(np.flatnonzero(edges == 1).tolist(),
                    (np.flatnonzero(edges == -1)-1).tolist(), strict=True))


def midpoint(pair):
    return sum(pair) / 2


def read_panel(fig, image):
    import numpy as np
    from PIL import Image
    with Image.open(image) as handle:
        ink = np.asarray(handle.convert("L")) == 0
    # The bottom border extends below the 0.4 tick; the sides go past ±6.
    left = int(np.flatnonzero(ink.sum(0) > 600)[0])
    bottom = int(np.flatnonzero(ink.sum(1) > 700)[-1])
    xs = [midpoint(s) for s in spans(ink[bottom-5]) if s[0] > left+6 and s[1] < ink.shape[1]-6]
    ys = [midpoint(s) for s in spans(ink[:bottom-5, left+5])]
    if (len(xs) != 7 or len(ys) != 7 or not all(133 <= x <= 137 for x in np.diff(xs))
            or not all(110 <= y <= 113 for y in np.diff(ys))):
        raise ValueError("unrecognized labeled ticks")
    rows = []
    for level in LEVELS:
        y = ys[5] + (ys[4]-ys[5])*(level-50)/10
        # ±0.5 pixel uncertainty on the tick centers, ±0.5 pixel cell extent.
        for j in range(math.ceil(y-1), math.floor(y+1)+1):
            strokes = [(a, b) for a, b in spans(ink[j]) if a > left+6 and b < ink.shape[1]-6]
            west = [s for s in strokes if s[1] < xs[3]][::-1]
            east = [s for s in strokes if s[0] > xs[3]]
            pumps = VISIBLE[fig, level]
            # Fig. 5: a stroke touches each end of the plotted domain at F=0.51.
            # Its center crossing is outside the frame, so report only the inner pairs.
            extra = int((fig, level) == (5, 51))
            if (len(west) != len(pumps)+extra or len(east) != len(west)
                    or len(strokes) != 2*len(west)
                    or (extra and (west[-1][0] > xs[0]+1 or east[-1][1] < xs[-1]-1))):
                raise ValueError(f"ambiguous or merged strokes in Fig. {fig}, row {j}")
            for e, (a, b), (c, d) in zip(pumps, west[:len(pumps)], east[:len(pumps)], strict=True):
                rows.append(dict(figure=fig, level=level, epsilon=e, xmin=xs[0], xmax=xs[-1],
                                 y50=ys[5], y60=ys[4], target=y, row=j,
                                 left_min=a, left_max=b, right_min=c, right_max=d))
    return rows


def extract(pdf):
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != JOURNAL:
        raise ValueError("expected the 18-page Caltech journal copy")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdfimages", "-f", "13", "-l", "16", str(pdf), str(Path(tmp)/"j")],
                       check=True)
        files = sorted(Path(tmp).glob("j-*.pbm"))
        return [r for fig, image in zip((5, 6, 7), files, strict=True)
                for r in read_panel(fig, image)]


def width_band(row):
    """Full width at one shared image row; endpoint and tick cells are closed."""
    scale = row["xmax"]-row["xmin"]
    a, b, c, d = [row[k] for k in ("left_min", "left_max", "right_min", "right_max")]
    return (12*(c-b-1)/(scale+1), 6*(c+d-a-b)/scale, 12*(d-a+1)/(scale-1))


def intersects(bands, width, tol=0.):
    return any(lo <= width+tol and width-tol <= hi for lo, _, hi in bands)


def full_width(fig, e, level):
    def gap(w):
        return model.simulate(fig, e, w)[0]-level/100
    if gap(0.) < 0:
        return None
    return 2*brentq(gap, 0, 16, xtol=1e-13)


def compare(strokes):
    results = []
    for (fig, level), visible in VISIBLE.items():
        for i, e in enumerate(PUMPS):
            selected = [r for r in strokes if (r["figure"], r["level"], r["epsilon"]) == (fig, level, e)]
            width = full_width(fig, e, level)
            paper = model.WIDTH[fig][i] if level == 51 and fig in (5, 6) else None
            status = "peak_below_level" if width is None else ("off_frame" if width > 12 else "visible")
            if (status == "visible") != (e in visible) or bool(selected) != (e in visible):
                raise ValueError("computed visibility differs from independently read panel")
            bands = [width_band(r) for r in selected]
            center = None
            if selected:
                nearest = min(selected, key=lambda r: (abs(r["row"]-r["target"]), r["row"]))
                center = width_band(nearest)[1]
            results.append(dict(figure=fig, epsilon=e, F=level/100, status=status, continuous=width,
                                printed=paper, delta_printed=None if paper is None else width-paper,
                                center=center, delta_center=None if center is None else width-center,
                                intervals=" ".join(f"[{lo:.8f},{hi:.8f}]" for lo, _, hi in bands),
                                root_in_ink=intersects(bands, width) if bands else None,
                                printed_in_ink=intersects(bands, paper) if bands and paper else None,
                                print_window_in_ink=intersects(bands, paper, .05) if bands and paper else None))
    return results


def exact_fidelity(fig, pump, frequency):
    """Rational evaluation of Eqs. (65), (71), independent of numeric gain search."""
    e, w = Q(str(pump)), Q(str(frequency))
    a, b = (1+e)**2+w*w, (1-e)**2+w*w
    if fig == 5:
        return a/(a+b)
    if fig == 6:
        return (a*a+b*b)/(a+b)**2
    raise ValueError("only the lossless panels have printed widths")


def edges():
    threshold = Q(51, 100)
    rows = []
    for fig in (5, 6):
        for e, width in zip(PUMPS, model.WIDTH[fig], strict=True):
            w = Q(str(width))/2
            here, outer = [exact_fidelity(fig, e, v) for v in (w, w+Q(1, 10))]
            # A continuous conservative half-width truncation gives a second explanation.
            root = full_width(fig, e, 51)
            rows.append(dict(figure=fig, epsilon=e, printed=width, calculated=root, delta=root-width,
                             strict=abs(root-width) <= .05, at_edge=float(here), outside=float(outer),
                             inside_margin=str(here-threshold), outside_margin=str(threshold-outer),
                             certified=here >= threshold > outer,
                             half_truncated=math.floor(root*5)/5))
    return rows


def common_axes(strokes, rows, fig):
    """Can *both* endpoints of every width share one set of tick positions?"""
    # Supplemental check. A nonpositive minimax error needs no pixel expansion.
    from itertools import product
    from scipy.optimize import linprog
    targets = {(round(100*r["F"]), r["epsilon"]):
               [r[k] for k in ("continuous", "printed") if r[k] is not None]
               for r in rows if r["figure"] == fig and r["center"] is not None}
    samples = [r for r in strokes if r["figure"] == fig and (r["level"], r["epsilon"]) in targets]
    axes = ("xmin", "xmax", "y50", "y60")
    bounds = [(samples[0][k]-.5, samples[0][k]+.5) for k in axes] + [(None, None)]
    choices = {k: sorted({r["row"] for r in samples if r["level"] == k})
               for k in sorted({level for level, e in targets})}
    trials = []
    for line_numbers in product(*choices.values()):
        lines = dict(zip(choices, line_numbers))
        lhs, rhs = [], []
        for k, line in lines.items():
            t = (k-50)/10
            lhs.extend([[0, 0, 1-t, t, 0], [0, 0, t-1, -t, 0]])
            rhs.extend([line+.5, .5-line])
        for r in samples:
            if r["row"] != lines[r["level"]]:
                continue
            for width in targets[r["level"], r["epsilon"]]:
                for sign, side in ((-1, "left"), (1, "right")):
                    t = .5 + sign*width/24
                    lhs.extend([[1-t, t, 0, 0, -1], [t-1, -t, 0, 0, -1]])
                    rhs.extend([r[side+"_max"]+.5, .5-r[side+"_min"]])
        res = linprog([0, 0, 0, 0, 1], A_ub=lhs, b_ub=rhs, bounds=bounds, method="highs")
        if res.status == 2:  # incompatible vertical rows
            continue
        if not res.success:
            raise ValueError(res.message)
        trials.append(dict(rows=lines, worst_px=round(res.fun, 9),
                           ticks={k:round(v, 9) for k, v in zip(axes, res.x[:4])}))
    best = min(trials, key=lambda t: t["worst_px"])
    return dict(figure=fig, roots=len(targets), printed=sum(len(v)-1 for v in targets.values()),
                feasible=best["worst_px"] <= 1e-8, best=best, trials=trials)


def plot(rows, strokes, path):
    """Intervals are graphical resolution, not confidence intervals."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    data = [r for r in rows if r["printed"] is not None]
    fig, ax = plt.subplots(figsize=(9, 5.7), layout="constrained")
    ax.axvspan(-.05, .05, facecolor="#fee9c8")
    ax.axvline(0, color="#944700", linewidth=1)
    ax.axhline(4.5, color="#d1d9e1")
    for i, r in enumerate(data):
        for s in strokes:
            if (s["figure"], s["level"], s["epsilon"]) == (r["figure"], 51, r["epsilon"]):
                lo, _, hi = width_band(s)
                ax.plot([lo-r["printed"], hi-r["printed"]], [i, i], color="#85bcce",
                        lw=6, solid_capstyle="butt")
        if r["status"] == "off_frame":
            ax.text(.35, i, "outside plot", color="#656f78", ha="left", va="center", fontsize=9)
        ax.scatter(r["delta_printed"], i, s=40, zorder=3, c="#063c56")
        ax.text(1.15, i, f'{r["delta_printed"]:+.4f}', ha="right", va="center", color="#063c56", transform=ax.get_yaxis_transform())
    ax.text(1.15, 1.035, "Difference", ha="right", transform=ax.transAxes, color="#063c56")
    ax.set_yticks(range(len(data)), [f'Fig. {r["figure"]}    ε = {r["epsilon"]:.1f}' for r in data])
    ax.set(xlim=(-.67, 1.1), ylim=(9.6, -.7), xlabel="Full width minus the published approximation (Δω)")
    ax.tick_params(length=0, pad=6)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_title("Broadband teleportation   /   F = 0.51", loc="left", weight="bold", pad=39)
    ax.legend(handles=[Line2D([], [], marker="o", color="#063c56", ls="", label="Continuous root"),
                       Line2D([], [], lw=6, color="#85bcce", label="Journal stroke range"),
                       Patch(color="#fee9c8", label="Original ±0.05")],
              loc="lower left", ncol=3, frameon=False, bbox_to_anchor=(0, 1))
    fig.savefig(path, dpi=140)
    plt.close(fig)


def archived():
    if hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() != REFERENCE_SHA:
        raise ValueError("unexpected journal stroke table")
    with ARCHIVE.open() as stream:
        return [{k: float(v) if k in ("epsilon", "xmin", "xmax", "y50", "y60", "target")
                 else int(v) for k, v in r.items()} for r in csv.DictReader(stream)]


def evaluate(strokes, output):
    rows = compare(strokes)
    checks = edges()
    _, text, original = model.evaluate(model.archived())
    for filename, table in [("reference", strokes), ("comparison", rows), ("edges", checks), ("text", text)]:
        write_table(output.with_name(filename+".csv"), table)
    def score(group, key):
        vals = [r[key] for r in group if r[key] is not None]
        return [sum(vals), len(vals)]
    # Under the exact common-grid hypothesis the step must divide the gcd of half-widths.
    half_widths = [Q(str(v))/2 for v in model.WIDTH[5]]
    if any((v*10).denominator != 1 for v in half_widths):
        raise ValueError("half-widths are not in tenths")
    ticks = [int(v*10) for v in half_widths]
    gcd_step = Q(math.gcd(*ticks), 10)
    x = half_widths[-1]
    half_step_f = exact_fidelity(5, 1, x+gcd_step/2)
    apparatus_w = 2*1.1*180/790
    vx, vp, f = direct(.77, apparatus_w, .9, .97)
    joint = [common_axes(strokes, rows, fig) for fig in (5, 6, 7)]
    data = dict(pdf_sha256=JOURNAL, original=original, common_axes=joint,
                journal={str(level):score([r for r in rows if r["F"] == level/100], "root_in_ink")
                         for level in LEVELS},
                printed_in_ink=score(rows, "printed_in_ink"),
                print_window_in_ink=score(rows, "print_window_in_ink"),
                original_width=score(checks, "strict"), conservative_edge=score(checks, "certified"),
                grid=dict(gcd_step=str(gcd_step), F_at_half_step=str(half_step_f),
                          unique_if_exact=all(r["certified"] for r in checks) and
                          gcd_step == Q(1, 10) and half_step_f >= Q(51, 100)),
                apparatus=dict(omega=apparatus_w, Vx=vx, Vp=vp, F=f),
                paper_reproduced=original["paper_reproduced"])
    plot(rows, strokes, output.with_name("comparison.png"))
    output.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="optional Caltech journal copy for re-extraction")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evaluate(extract(args.pdf) if args.pdf else archived(), args.output)
