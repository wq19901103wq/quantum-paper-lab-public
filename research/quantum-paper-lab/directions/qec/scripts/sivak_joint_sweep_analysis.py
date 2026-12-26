"""Compare joint Fig. 5c runs with the paper and independent-factor predictions."""
import argparse
import json
from pathlib import Path

import numpy as np

from sivak_scaling import DATA, fit, read, write_csv
from sivak_sensitivity_analysis import check_run, derivative, series
from sivak_static_analysis import velocities

FLOOR = DATA.parent / "sivak-floor-sweep-20261225"
SENS = DATA.parent / "sivak-sensitivity-sweep-20261225"
DISTANCES = (3, 5, 7)
SETTINGS = ((1, .008, 2), (1, .008, 4), (1, .004, 4), (10, .001, 2), (10, .001, 4))


def samples(folder, p, d, tag):
    root = folder / f"P{p}_d{d}_{tag}"
    if (root / "failed.txt").exists():
        raise ValueError(f"Failed training in {root}")
    return check_run(root / f"P{p}_d{d}", d, p, reference_dir=root)


def fixed_points(ev, ref, d):
    """Use the 500-epoch central differences from the two single-factor sweeps."""
    points = velocities(ev, ref, True)
    return np.array([(x, y) for _, x, y in points]).reshape(-1, 2)


def predict(p, w, f, distances):
    """All four point clouds must cover the same distances."""
    def pooled(folder, tag):
        parts = [fixed_points(*samples(folder, p, d, tag), d) for d in distances]
        if any(len(part) < 5 for part in parts):
            raise ValueError(f"Insufficient control observations for P={p}, {tag}")
        x, y = np.concatenate(parts).T
        return float((x @ y) / (x @ x))

    anchor = .008 if p == 1 else .001
    sens = pooled(SENS, f"w{anchor:g}")
    factor = (w / anchor) ** .55 if w != anchor else 1.
    base, floor = pooled(FLOOR, "f1"), pooled(FLOOR, f"f{f}")
    return dict(sensitivity=sens, interpolation=factor, floor=floor, baseline=base,
                prediction=sens * factor * floor / base)


def compare(groups, p, w, f, window, red):
    """Compare each distance and pool the actual points over eligible distances."""
    rows = []
    keep = [d for d, (local, _) in groups.items() if len(local) >= 5]
    if keep:
        groups["all"] = tuple(np.concatenate(parts) for parts in zip(*(groups[d] for d in keep)))
    for d, (local, paper) in groups.items():
        x, y = paper.T
        reference = float((x @ y) / (x @ x))
        row = dict(P=p, mean_omega=w, floor_scale=f, window=window, d=d,
                   distances=",".join(map(str, keep)) if d == "all" else str(d),
                   n=len(local), paper_n=len(paper), scatter=reference,
                   slope=None, scatter_delta=None, red=red, delta=None, relative=None,
                   within_10pct=None)
        if len(local) >= 5:
            x, y = local.T
            if red is None:
                row["slope"] = float((x @ y) / (x @ x))
            else:
                row.update(fit(x, y, red))
            row["scatter_delta"] = row["slope"] - reference
        rows.append(row)
    return rows


def analyze(folder):
    paper = read(DATA, "fig5c")
    rows, predictions = [], []
    for p, w, f in SETTINGS:
        tag = f"w{w:g}_f{f}"
        red = float(paper.red_slope[paper.P == p][0])
        windows = {"fixed": {}, "figure": {}, "eq8": {}}
        for d in DISTANCES:
            ev, ref = samples(folder, p, d, tag)
            src = paper[(paper.P == p) & (paper.d == d)]
            visible = (src.visible == 1) & (src.x > 0) & (src.x < 1)
            scatter = np.column_stack((src.x, src.y))[visible]
            windows["fixed"][d] = (fixed_points(ev, ref, d), scatter)
            for name, axis in (("figure", "reciprocal"), ("eq8", "eq8")):
                x, y, ok = series(ev[:len(src)], ref, d, axis)
                if axis == "eq8":
                    u = src.x / (1 + src.x)
                    scatter = np.column_stack((u, derivative(u)))[visible]
                windows[name][d] = (np.column_stack((x, y))[ok], scatter)
        for name, groups in windows.items():
            result = compare(groups, p, w, f, name, None if name == "eq8" else red)
            rows.extend(result)
            if name == "fixed" and result[-1]["d"] == "all":
                merged = result[-1]
                ds = [r["d"] for r in result[:-1] if r["slope"] is not None]
                pred = predict(p, w, f, ds)
                value = merged["slope"]
                predictions.append(dict(P=p, mean_omega=w, floor_scale=f, distances=ds,
                                        **pred, measured=value, delta=value-pred["prediction"],
                                        ratio=value/pred["prediction"]))
    return dict(paper_reproduced=False, slopes=rows, predictions=predictions)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path, nargs="?", default=DATA.parent / "sivak-joint-sweep-20261225")
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    metrics = analyze(args.folder)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n")
    write_csv(args.output.with_name("comparison.csv"), metrics["slopes"])


if __name__ == "__main__":
    main()
