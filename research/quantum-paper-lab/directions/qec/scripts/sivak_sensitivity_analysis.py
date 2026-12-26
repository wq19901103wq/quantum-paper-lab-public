"""Contrast Fig. 5c velocity estimates at fixed per-gate and per-control sensitivity."""
import argparse
import json
from pathlib import Path

import numpy as np

from sivak_scaling import DATA, read, write_csv

RUN = DATA.parent/"sivak-sensitivity-20261219"
OLD = DATA.parent/"rl-qec-static-20261213"
START = dict(zip(range(3, 16, 2), [10, 20, 30, 40, 40, 50, 50]))
MIN_COUNT = 25


def derivative(x):
    """Return -100 dx/dt on the original unfiltered ten-epoch grid."""
    return -10*np.gradient(x, edge_order=2)


def check_paper(b, c):
    checks = []
    for p in (1, 10, 30):
        for d in START:
            rows = c[(c.P == p) & (c.d == d)]
            if not np.array_equal(rows["index"], np.arange(len(rows))):
                raise ValueError("Missing or reordered marker")
            y = derivative(rows.x)
            if p == 30:
                # These are clipped traces. Read the previous epoch from Fig. 5b.
                prev = b[(b.d == d) & (b.epoch == START[d]-10)]
                prev_x = (prev.ler.item()/prev.floor.item())**(2/(d+1))-1
                y[0] = 5*(prev_x-rows.x[1])
            for i, r in enumerate(rows):
                kind = ("linked" if p == 30 else "forward") if not i else (
                    "backward" if i == len(rows)-1 else "central")
                checks.append(dict(P=p, d=d, index=i, object=int(r.object), visible=int(r.visible),
                                   method=kind, x=r.x, y=r.y, estimate=y[i], delta=y[i]-r.y,
                                   matches=bool(abs(y[i]-r.y) <= .0001)))
    return checks


def inferred_ler(b, c):
    """The missing d=5, t=390 value from Fig. 5c, not a direct Fig. 5b reading."""
    marker = c[(c.P == 30) & (c.d == 5)]
    mid = (390-START[5])//10
    if np.any((b.d == 5) & (b.epoch == 390)):
        raise ValueError("Recheck Fig. 5b archive")
    gaps = [marker.x[mid], marker.x[mid-2]-marker.y[mid-1]/5,
            marker.x[mid+2]+marker.y[mid+1]/5]
    return [float(b.floor[b.d == 5][0]*(1+x)**3) for x in gaps]


def fit(x, y, keep):
    """Origin-constrained fit; a negative speed is still an observation."""
    if keep.sum() < 5:
        return None
    a = x[keep]
    return float((a@y[keep])/(a@a))


def eligible(counts, floor):
    """A derivative needs the two adjacent samples, or all three edge samples."""
    ok = (counts >= MIN_COUNT) & (floor >= MIN_COUNT)
    out = ok.copy()
    out[1:-1] &= ok[2:] & ok[:-2]
    out[0], out[-1] = out[1], out[-2]
    return out


def gap(ler, ref, d, coordinate):
    with np.errstate(divide="ignore", invalid="ignore"):
        z = (ler/ref)**(2/(d+1))
        return z-1 if coordinate == "reciprocal" else 1-1/z


def series(ev, floor, d, coordinate):
    x = gap(ev.ler, floor.ler, d, coordinate)
    y = derivative(x)
    ok = eligible(ev.failures, floor.failures)
    ok &= (x > 0) & ((x < 1) if coordinate == "reciprocal" else (x <= .5))
    return x, y, ok


def summarize(ev, floor, paper, d, coordinate):
    n = len(paper)
    x, y, ok = series(ev[:n], floor, d, coordinate)
    xx, yy, full = series(ev, floor, d, coordinate)
    interior = full.copy()
    interior[[0, -1]] = False
    use = ok.copy()
    use[[0, -1]] = False
    red = paper.red_slope[0]
    slope = fit(x, y, ok)
    out = dict(n=int(ok.sum()), slope=slope, interior=fit(x, y, use), red=red,
               continuous=fit(xx[:n], yy[:n], full[:n]), full=fit(xx, yy, full),
               full_interior=fit(xx, yy, interior), full_n=int(full.sum()),
               rel=None if slope is None else slope/red-1,
               close=bool(slope is not None and abs(slope/red-1) <= .10))
    if coordinate == "reciprocal":
        ref = (paper.visible == 1) & (paper.x > 0) & (paper.x < 1)
        paired = ref & ok
        out.update(paper_slope=fit(paper.x, paper.y, ref), paired_n=int(paired.sum()),
                   paired_fit=fit(x, y, paired), paired_paper=fit(paper.x, paper.y, paired),
                   x_mae=float(np.abs(x-paper.x).mean()))
    return out


def check_run(folder, d, p, *, reference_dir=None):
    base = read(reference_dir or folder, "reference")
    ev, tr, job = [read(folder, f) for f in ("evaluation", "training", "completed")]
    if job.controls != p*(2*d*d-1+4*d*(d-1)) or base.epoch != -1:
        raise ValueError(f"Control count or reference mismatch in {folder}")
    key = d*10**6+p*30000
    if (job.d, job.P, job.seed, job.epochs, job.candidates, job.shots, job.cycles) != (
            d, p, key, 500, 40, 4096, 10):
        raise ValueError(f"Training configuration mismatch in {folder}")
    if not (np.array_equal(tr.epoch, np.arange(500)) and np.array_equal(tr.seed, key+tr.epoch*40)
            and np.array_equal(ev.epoch, np.arange(0, 501, 10))
            and np.array_equal(ev.seed, key+25000+ev.epoch)
            and np.all(ev.shots[:-1] == 2**{3:17, 5:18, 7:20}[d])
            and ev.shots[-1] == 2**20 and base.seed == key+29999 and base.shots == 2**22):
        raise ValueError(f"Missing samples in {folder}")
    for rows in (ev, base):
        if not (np.all(rows.P == p) and np.all(rows.d == d)
                and np.allclose(rows.ler, (1-(1-2*rows.failures/rows.shots)**.1)/2, atol=1e-15, rtol=0)):
            raise ValueError("Mismatched logical error rate")
    return ev, base


def support_check(folder, b, c, points):
    """Post hoc: compare the same upper gap and reconstruct Eq. (8) from the PDF."""
    rows = []
    for p in (1, 10, 30):
        for model in (("fixed", "pilot") if p != 30 else ("pilot",)):
            for axis in ("reciprocal", "eq8"):
                stacked = []
                for d in (3, 5, 7):
                    src = c[(c.P == p) & (c.d == d)]
                    first = START[d]//10 if p == 30 else 0
                    if p == 30:
                        trace = read(DATA.parent/f"rl-qec-threshold-20261214/pilot/P30_d{d}", "evaluation")
                        ev, base = trace[1:], trace[0]
                        if not np.array_equal(ev.epoch, np.arange(0, 501, 10)):
                            raise ValueError("Missing P=30 evaluations")
                    else:
                        path = folder/"pilot" if model == "pilot" else folder
                        ev = read(path/f"P{p}_d{d}", "evaluation")
                        base = read(path/f"P{p}_d{d}", "reference")
                    x, y, use = [v[first:] for v in series(ev[:first+len(src)], base, d, axis)]
                    if p == 30:
                        for i in range(len(x)):
                            points.append(dict(P=p, d=d, model=model, axis=axis, epoch=ev.epoch[first+i],
                                               x=x[i], y=y[i], eligible=bool(use[i])))
                    ref = (src.visible == 1) & (src.x > 0) & (src.x < 1)
                    u, v = src.x, src.y
                    if axis == "eq8":
                        if first:
                            prev = b[(b.d == d) & (b.epoch == START[d]-10)]
                            u = np.r_[(prev.ler/prev.floor)**(2/(d+1))-1, u]
                        u = u/(1+u)
                        v = derivative(u)
                        if first:
                            u, v = u[1:], v[1:]
                    cap = float(u[ref].max())
                    common = use & (x <= cap)
                    stacked.append((x, y, use, common, u, v, ref))
                    rows.append(support_row(p, model, axis, d, cap, *stacked[-1]))
                rows.append(support_row(p, model, axis, "pooled", None,
                                        *(np.concatenate(col) for col in zip(*stacked))))
    return rows


def support_row(p, model, axis, d, cap, x, y, use, common, u, v, ref):
    return dict(P=p, model=model, axis=axis, d=d, cap=cap,
                paper=fit(u, v, ref), paper_n=int(ref.sum()), local=fit(x, y, use), n=int(use.sum()),
                capped=fit(x, y, common), capped_n=int(common.sum()))


def plot(c, points, support, dest):
    """Plot the same reciprocal-coordinate sample selection as the fit."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    gray, teal, blue, red = "#545f6c", "#008679", "#3356bb", "#c03838"
    labels = [("fixed", teal, "Fixed sensitivity"), ("pilot", blue, "Threshold protocol")]
    fig, grid = plt.subplots(3, 2, figsize=(10, 9), width_ratios=[1.25, 1])
    fig.subplots_adjust(top=.87, left=.09, bottom=.085, right=.96, hspace=.48, wspace=.25)
    for p, (scatter, lines) in zip((1, 10, 30), grid):
        paper = c[(c.P == p) & (c.d <= 7) & (c.visible == 1) & (c.x > 0) & (c.x < 1)]
        slope = paper.red_slope[0]
        scatter.scatter(paper.x, paper.y, s=15, facecolors="none", edgecolors=gray, lw=.9)
        xs = np.linspace(0, 1, 200)
        scatter.plot(xs, slope*xs, color=red, lw=1.4, ls="--")
        lines.axhline(slope, color=red, lw=1.4, ls="--")
        rows = [r for r in support if r["P"] == p and r["axis"] == "reciprocal" and r["d"] != "pooled"]
        ref = [r for r in rows if r["model"] == "pilot"]
        lines.scatter([r["d"] for r in ref], [r["paper"] for r in ref], facecolors="none", edgecolors=gray)
        for model, color, label in labels:
            if p == 30 and model == "fixed":
                continue
            dots = [r for r in points if r["model"] == model and r["P"] == p and
                    r["axis"] == "reciprocal" and r["eligible"]]
            scatter.scatter([r["x"] for r in dots], [r["y"] for r in dots], color=color, s=12, alpha=.68)
            line = [r for r in rows if r["model"] == model]
            lines.plot([r["d"] for r in line], [r["local"] for r in line], color=color, lw=1.6, marker="o")
        scatter.set(title=f"P = {p}     |     Speed vs. gap", xlim=(-.015,1.01),
                    ylim=(-.65, {1: 6.7, 10: 4.25, 30: 1.85}[p]), ylabel=r"Speed  $-100\,dx/dt$")
        scatter.axhline(0, color=gray, lw=.5)
        lines.set(title=f"Fitted slope    /    paper line {slope:.3f}", xlim=(2.6,7.4),
                  xticks=[3,5,7], ylim=(0, max(slope, max(r["paper"] for r in ref))*1.11))
        for ax in (scatter, lines):
            ax.spines[["top","right"]].set_visible(False)
            ax.grid(axis="y", alpha=.18)
            ax.set_axisbelow(True)
    grid[2, 0].set_xlabel(r"Reciprocal gap  $x=(L/L_*)^{2/(d+1)}-1$")
    grid[2, 1].set_xlabel("Code distance  d")
    fig.suptitle("Sivak et al.   /   Fig. 5c     •     Local training at three code distances", y=.984,
                 fontsize=15, weight="bold")
    fig.legend(handles=[Line2D([], [], marker="o", mfc="none", color=gray, ls="", label="Paper (d = 3, 5, 7)"),
                        Line2D([], [], color=red, ls="--", label="Paper fit (all d)"),
                        *[Line2D([], [], color=color, marker="o", label=label) for _,color,label in labels]],
               loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(.5,.95), fontsize=10)
    fig.savefig(dest, dpi=145)
    plt.close(fig)


def analyze(folder, output):
    c, b = read(DATA, "fig5c"), read(DATA, "fig5b")
    checks = check_paper(b, c)
    comparison, fits = [], []
    total = 0
    points = []
    for p in (1, 10):
        for d in (3, 5, 7):
            tag = f"P{p}_d{d}"
            paper = c[(c.P == p) & (c.d == d)]
            old = read(OLD/tag, "evaluation")
            common = read(OLD/f"P30_d{d}", "evaluation")[0]
            ev, base = check_run(folder/tag, d, p)
            pilot, pilot_ref = check_run(folder/"pilot"/tag, d, p)
            total += int(ev.shots.sum()+base.shots+pilot.shots.sum()+pilot_ref.shots)
            crossed = bool(pilot.physical[0] > .00179 > pilot.physical[-1])
            start = gap(pilot.ler[0], pilot_ref.ler, d, "reciprocal")
            ref = paper.x[0]
            contrast = [gap(a.ler[0], r.ler, d, "reciprocal")
                        for a, r in ((old, common), (ev, common), (ev, base))]
            comparison.append(dict(P=p, d=d, paper=ref, previous=contrast[0],
                same_floor=contrast[1], current=contrast[2], delta=contrast[2]-ref,
                physical_start=ev.physical[0], above_threshold=bool(ev.physical[0] > .00179),
                ler_start=ev.ler[0], ler_end=ev.ler[-1], floor=float(base.ler),
                separated=bool(ev.hi[-1] < ev.lo[0]), pilot=start, pilot_delta=start-ref,
                pilot_physical_start=pilot.physical[0], pilot_physical_end=pilot.physical[-1],
                pilot_plain_start=pilot.plain_x[0], pilot_plain_end=pilot.plain_x[-1],
                pilot_cross_at=int(pilot.epoch[pilot.physical < .00179][0]) if crossed else None,
                pilot_ler_start=pilot.ler[0], pilot_ler_end=pilot.ler[-1],
                pilot_floor=float(pilot_ref.ler), pilot_separated=bool(pilot.hi[-1] < pilot.lo[0])))
            for mode, a, r in (("previous", old, common), ("fixed_common", ev, common),
                               ("fixed", ev, base), ("pilot", pilot, pilot_ref)):
                for coord in ("reciprocal", "eq8"):
                    x, y, ok = series(a[:len(paper)], r, d, coord)
                    for i in range(len(x)):
                        points.append(dict(P=p, d=d, model=mode, axis=coord, epoch=a.epoch[i],
                                           x=x[i], y=y[i], eligible=bool(ok[i])))
                    fits.append(dict(P=p, d=d, model=mode, axis=coord,
                                     **summarize(a, r, paper, d, coord)))
    p1 = c[c.P == 1]
    edge = p1["index"] == 0
    result = dict(paper_reproduced=False, training_cycles=12*500*40*4096*10, evaluation_shots=total,
                  pilot_extra_cycles=6*40*4096*10,
                  pilot_crossed=sum(z["pilot_cross_at"] is not None for z in comparison),
                  pilot_nonoverlapping_intervals=sum(z["pilot_separated"] for z in comparison),
                  within_ten_percent={m:{axis:sum(z["close"] for z in fits
                      if z["model"] == m and z["axis"] == axis) for axis in ("reciprocal", "eq8")}
                      for m in ("fixed", "pilot")},
                  initial_above_threshold=sum(z["above_threshold"] for z in comparison),
                  nonoverlapping_intervals=sum(z["separated"] for z in comparison),
                  marker_counts={kind:[sum(z["matches"] for z in checks if z["method"] == kind),
                                       sum(z["method"] == kind for z in checks)]
                                 for kind in ("central","forward","backward","linked")},
                  inconsistent=[z["object"] for z in checks if not z["matches"]],
                  p1_initial_share=float((p1.x[edge]@p1.x[edge])/(p1.x@p1.x)),
                  p1_full=fit(p1.x,p1.y,np.ones(len(p1), bool)), p1_without_start=fit(p1.x,p1.y,~edge),
                  d5_epoch390_inferred=inferred_ler(b, c),
                  initial_mae={k:float(np.mean([abs(z[k]-z["paper"]) for z in comparison]))
                               for k in ("previous","same_floor","current","pilot")})
    support = support_check(folder, b, c, points)
    result["pooled"] = [row for row in support if row["d"] == "pooled"]
    output.parent.mkdir(parents=True, exist_ok=True)
    write_csv(output.with_name("comparison.csv"), comparison)
    write_csv(output.with_name("markers.csv"), checks)
    write_csv(output.with_name("points.csv"), points)
    write_csv(output.with_name("support.csv"), support)
    fields = sorted(set().union(*(row.keys() for row in fits)))
    write_csv(output.with_name("slopes.csv"), [{k:r.get(k) for k in fields} for r in fits])
    plot(c, points, support, output.with_name("comparison.png"))
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input", type=Path, default=RUN)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    analyze(args.input, args.output)
