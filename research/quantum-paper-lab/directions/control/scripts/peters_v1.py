"""Compare separate Peters v1 simulations, author archives and printed values."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import curve_fit

from digitize_peters_v1 import AXES as TICKS, IDEAL
from prepare_peters_v1 import AXES, GRID, MODELS, FORCE, ROOT
from peters_online import LOG, ROOT as ONLINE, bin_log, crossing, require

# Table I, arXiv v1 p. 7, in print order. No input to a fit or a selection rule.
TABLE = np.array([
    [[.846, .839, .871, .852], [.979, .759, .790, .837], [.814, .380, .757, .616]],
    [[.984, .899, .957, .946], [.975, .598, .790, .772], [.991, .602, .734, .759]],
    [[.913, .869, .913, .898], [.977, .674, .790, .804], [.898, .478, .746, .684]],
])
NAMES = ("survival", "cooling_us", "energy_uK")
GROUPS = (*AXES, "combined")


def cooling(trace):
    """Weighted three-parameter fit on all supported time samples."""
    keep = trace[:, 2] >= 200
    if keep.sum() < 10:
        return np.nan, np.nan
    t = np.flatnonzero(keep)*27.3/1e6
    y, se = trace[keep, :2].T
    valid = np.isfinite(se) & (se > 0)
    se = np.where(valid, se, np.median(se[valid]) if valid.any() else 1.)
    base = np.clip(y[-10:].mean(), 0, y.max())
    p0 = [max(y[0]-base, 1e-9), max(np.ptp(t)/3, 1e-6), base]

    def decay(time, amplitude, tau, offset):
        return amplitude*np.exp(-time/tau)+offset

    try:
        fit, cov = curve_fit(decay, t, y, sigma=se, absolute_sigma=True, p0=p0,
                             bounds=([0, 1e-6, 0], [np.inf, 1., max(y.max(), 1e-9)]),
                             maxfev=5000)
    except RuntimeError:
        return np.nan, np.nan
    tau, err = fit[1], np.sqrt(cov[1, 1])
    if (0 < tau < 1. and err < tau and
            np.sum((y-decay(t, *fit))**2) < .1*np.sum((y-y.mean())**2)):
        return tau*1e6, err*1e6
    return np.nan, np.nan


def points(data, index=19):
    traces = data["traces"][:, :3]
    result = np.full((len(GRID), 3, 3, 2), np.nan)
    result[:, :, 0] = data["survival"][:, :3]
    for i, j in np.ndindex(traces.shape[:2]):
        trace = traces[i, j]
        result[i, j, 1] = cooling(trace)
        if trace[index, 2] >= 200:
            result[i, j, 2] = trace[index, :2]
    return result


def displayed(series):
    """The extra clipping in reproduce_fig4.py does not apply to Table I."""
    a = series.copy()
    tau, energy = a[:, :, 1], a[:, :, 2]
    limit = np.array([100 if ax == AXES[0] else 200 for ax, _ in GRID])[:, None]
    tau[(tau[:, :, 0] <= 1) | (tau[:, :, 1] >= limit)] = np.nan
    energy[(energy[:, :, 0] >= 600) | (energy[:, :, 1] >= 50)] = np.nan
    return a


def peak_width(x, y, maximize):
    ok = np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 2:
        raise ValueError("not enough supported points for a width")
    best = np.argmax(y) if maximize else np.argmin(y)
    peak, at = y[best], x[best]
    grid = np.linspace(x[0], x[-1], 1000)
    z = np.interp(grid, x, y)
    threshold = peak*(.5 if maximize else 1.5)
    good = z >= threshold if maximize else z <= threshold
    changes = grid[:-1][good[:-1] != good[1:]]
    left, right = changes[changes < at], changes[changes > at]
    # The published routine uses a qualifying endpoint even for disjoint intervals.
    a = x[0] if good[0] else left[-1]
    b = x[-1] if good[-1] else right[0]
    return peak, at, a, b, b-a


def score(series):
    table = np.empty_like(TABLE)
    details = np.empty((2, 3, 3, 5))
    for i, axis in enumerate(AXES):
        use = np.array([k == axis for k, _ in GRID])
        x = np.array([v for k, v in GRID if k == axis])
        for k in range(3):
            for j in range(3):
                details[i, j, k] = peak_width(x, series[use, j, k, 0], k == 0)
            peak, width = details[i, :, k, [0, 4]]
            efficacy = peak/peak.max() if k == 0 else peak.min()/peak
            table[i, :, k] = np.sqrt(efficacy*width/width.max())
    table[2, :, :3] = np.sqrt(table[0, :, :3]*table[1, :, :3])
    table[:, :, 3] = np.cbrt(table[:, :, :3].prod(axis=-1))
    return table, details


def crosscheck(pdf, ref, baseline):
    # Verify the same-data fit, visibility mask and vector coordinates before
    # measuring how much an independent Monte Carlo sample changes each point.
    official = ref["official"]
    np.testing.assert_array_equal(np.isnan(official), np.isnan(baseline))
    max_delta = np.nanmax(abs(official-baseline), axis=(0, 1, 3))
    require((max_delta <= [1e-6, .1, 1e-6]).all(), "archive formulas")
    fig3, fig4 = pdf["fig3"], pdf["fig4"]
    archived = displayed(baseline)[:, :, :, 0]
    np.testing.assert_array_equal(np.isnan(fig4), np.isnan(archived))
    d3 = abs(fig3-ref["survival"][:, [0, 3], 0])
    d4 = abs(fig4-archived)
    scales = [abs((a[5]-a[4])/(a[7]-a[6])) for a in TICKS[:6]]
    unit = np.array([scales[:3] if k == AXES[0] else scales[3:] for k, _ in GRID])
    require(d3.max()*pdf["scale3"]*(IDEAL[0][5]-IDEAL[0][4]) <= .5, "Fig 3 PDF")
    require(np.nanmax(d4*unit[:, None, :]*pdf["scale4"]) <= .5, "Fig 4 PDF")
    return dict(fig3_vertices=int(d3.size), fig3_max_delta=float(d3.max()),
                fig4_vertices=np.isfinite(d4).sum(axis=(0, 1)).tolist(),
                fig4_max_delta=np.nanmax(d4, axis=(0, 1)).tolist(),
                formula_counts=np.isfinite(baseline[..., 0]).sum(axis=(0, 1)).tolist(),
                formula_max_delta=max_delta.tolist())


def write_csv(folder, file, header, rows):
    with (folder/file).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        w.writerows(rows)


def compare_sweeps(folder, pdf, ref, new, a, b):
    rows, stats = [], {}

    def point(panel, axis, x, model, metric, vertex, archive, local, shown, n, alt):
        y, se = archive
        z, err = local
        delta = z-y
        limit = 3*np.hypot(se, err)
        if not np.isfinite(vertex):
            status = "added" if shown else "neither"
        elif not shown:
            status = "missing"
        else:
            status = "matched" if abs(delta) <= limit else "outside"
        counts = stats.setdefault(panel, dict(matched=0, outside=0, missing=0, added=0, neither=0))
        counts[status] += 1
        rows.append((panel, axis, x, model, metric, vertex, y, se, z, err, delta, limit,
                     status, n, alt))

    shown = displayed(b)
    f3, f4 = pdf["fig3"], pdf["fig4"]
    old, fresh = ref["survival"], new["survival"]
    traces = new["traces"]
    for i, (axis, x) in enumerate(GRID):
        off = AXES.index(axis)
        for j, m in enumerate([0, 3]):
            point("3"+"ab"[off], axis, x, MODELS[m], NAMES[0], f3[i, j],
                  old[i, m], fresh[i, m], True, 4000, "")
        for j, k in np.ndindex(3, 3):
            t = traces[i, j]
            point("4"+"abcdef"[off*3+k], axis, x, MODELS[j], NAMES[k], f4[i, j, k],
                  a[i, j, k], b[i, j, k], np.isfinite(shown[i, j, k, 0]),
                  (4000, int((t[:, 2] >= 200).sum()), int(t[19, 2]))[k],
                  t[20, 0] if k == 2 and t[20, 2] >= 200 else "")
    write_csv(folder, "points.csv", "panel axis x model metric PDF author author_SE local local_SE "
              "delta_from_author limit_3SE status local_episodes_or_fit_points energy_at_546us", rows)
    return stats


def table_comparison(folder, ref, a, b, traces):
    old, old_details = score(a)
    new, new_details = score(b)
    error = abs(old-ref["table"]).max()
    require(error <= 1e-6, "disagreement with author Table I")
    later = b.copy()
    alt = traces[:, :3, 20]
    later[:, :, 2] = np.where(alt[:, :, 2:] >= 200, alt[:, :, :2], np.nan)
    sensitivity, _ = score(later)
    names = (*NAMES, "overall")
    write_csv(folder, "table1.csv",
              "group model metric printed archive archive_delta local local_delta within_0.0005 local_546us",
              ((GROUPS[i], MODELS[j], names[k], TABLE[i, j, k], old[i, j, k], old[i, j, k]-TABLE[i, j, k],
                new[i, j, k], new[i, j, k]-TABLE[i, j, k], abs(new[i, j, k]-TABLE[i, j, k]) <= .0005,
                sensitivity[i, j, k]) for i, j, k in np.ndindex(TABLE.shape)))
    write_csv(folder, "widths.csv", "source group model metric peak x_peak lower upper width",
              ((label, GROUPS[i], MODELS[j], NAMES[k], *d[i, j, k])
               for label, d in (("archive", old_details), ("local", new_details))
               for i, j, k in np.ndindex(d.shape[:3])))

    def order(t):
        return [[MODELS[i] for i in row] for row in np.argsort(-t[:, :, 3], axis=1)]

    return dict(max_archive_difference=float(error), archive_matched=int((abs(old-TABLE) <= .0005).sum()),
                local_matched=int((abs(new-TABLE) <= .0005).sum()), printed_order=order(TABLE),
                local_order=order(new), overall=new[:, :, 3].tolist(),
                overall_delta=(new-TABLE)[:, :, 3].tolist(),
                overall_546us=sensitivity[:, :, 3].tolist())


def friction(folder, pdf, new):
    rows, summary = [], {}
    for i, model in enumerate(FORCE):
        v, a, n = new["curves"][i].T
        v, a, n = (x[np.isfinite(v)] for x in (v, a, n))
        x, y = pdf[model].T
        interp = np.interp(x, v, a, left=np.nan, right=np.nan)
        rmse = float(np.sqrt(np.nanmean((interp-y)**2)))
        rows.extend((model, *r) for r in zip(x, y, interp, interp-y))
        selected = np.array([[v[j], a[j]] for j in (a.argmax(), a.argmin())])
        target = np.array([[x[j], y[j]] for j in (y.argmax(), y.argmin())])
        hist, author = new["hist"][i], pdf["hist"][i]
        tv = float(abs(hist/hist.sum()-author/author.sum()).sum()/2)
        diff = selected-target
        summary[model] = dict(trapped=int(new["trapped"][i]), pairs=int(new["force_stats"][i, 0]),
                              in_pdf_frame=int(hist.sum()), tv=tv, original=target.tolist(),
                              local=selected.tolist(), delta=diff.tolist(), rmse=rmse,
                              shared_points=int(np.isfinite(interp).sum()),
                              peak_match=bool((abs(diff) <= [.02, 50]).all()),
                              shape_match=bool(tv <= .1 and rmse <= 50))
    write_csv(folder, "friction.csv", "model PDF_v PDF_acceleration local_interpolated delta", rows)
    for label in ("original", "local"):
        mlp, diff = [np.array(summary[m][label])[:, 1] for m in FORCE]
        summary[label+"_ratio"] = (mlp/diff).tolist()
    summary["ratio_match"] = all(1.8 <= x <= 2.2 for x in summary["local_ratio"])
    return summary


def training(folder):
    groups = [bin_log(path)[0] for path in (LOG, ONLINE/"online.csv")]
    count = min(sum(phase == "train" for phase, _ in g) for g in groups)
    rows, both = [], []
    for window in range(1, count+1):
        a, b = [crossing(g, window) for g in groups]
        if a["within_half_bin"] and b["within_half_bin"]:
            both.append(window)
        rows.append((window, a["final"], a["first"], a["delta"], b["final"], b["first"], b["delta"]))
    write_csv(folder, "training.csv", "tail_bins author_reward author_first author_delta "
              "trained_reward trained_first trained_delta", rows)
    return dict(author=crossing(groups[0]), trained=crossing(groups[1]),
                author_ten=crossing(groups[0], 10), trained_ten=crossing(groups[1], 10),
                windows=count, both_pass=both)


def compare(inputs, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    sampling = json.loads((inputs/"sampling.json").read_text())
    require(sampling["episodes"] == 768000 and sampling["blocks"] == 3840, "partial generation")
    cal = json.loads((inputs/"calibration.json").read_text())["panels"]
    with np.load(inputs/"paper.npz") as pdf, np.load(inputs/"reference.npz") as ref, \
            np.load(inputs/"local.npz") as local:
        a, b = points(ref), points(local)
        result = dict(episodes=sampling["episodes"], failed_draws=len(sampling["failures"]),
                      archive=crosscheck(pdf, ref, a),
                      panels=compare_sweeps(output.parent, pdf, ref, local, a, b),
                      table1=table_comparison(output.parent, ref, a, b, local["traces"]),
                      friction=friction(output.parent, pdf, local),
                      calibration={k: {f: t for f, t in v.items() if f != "rows"} for k, v in cal.items()},
                      training=training(output.parent))
    output.write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.inputs, args.output)
    print(result["panels"], result["table1"]["local_matched"], result["training"]["trained"])
