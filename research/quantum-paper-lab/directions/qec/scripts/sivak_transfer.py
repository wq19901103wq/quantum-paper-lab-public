"""Transfer existing common cutoffs to saved SPEED trajectories; stdlib only."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "results/rl-qec-speed-20261214"
CUT = ROOT / "results/sivak-cutoff-20261216/metrics.json"
DS = tuple(range(3, 16, 2))
SOURCES = ("paper", "r0", "r1", "r2")
AXES = ("caption", "reciprocal")


def load(path):
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    out = {}
    for r in rows:
        key = (r["axis"], r["source"], int(r["d"]), int(r["epoch"]))
        if key in out:
            raise ValueError("duplicate centre")
        out[key] = (
            float(r["x"]) if r["x"] else None,
            float(r["y"]) if r["y"] else None,
            r["eligible"] == "True",
        )
    return out


def intervals(data, tol):
    a = next(
        s
        for s in data["scenarios"]
        if s["mode"] == "all" and s["five_each"] and s["tolerance"] == tol
    )
    while "same_summary_as" in a:
        a = data["scenarios"][a["same_summary_as"]]
    return a["intervals_open_left_closed_right"]


def probes(bounds, xs):
    """For (a,b], test each allowed singleton and each intervening open cell."""
    for a, b in bounds:
        if b is None:
            raise ValueError("unbounded compatible range")
        grid = sorted({a, b} | {x for x in xs if a < x < b})
        for lo, hi in zip(grid, grid[1:]):
            mid = lo + (hi - lo) / 2
            if not lo < mid < hi:
                mid = math.nextafter(lo, hi)
            if lo < mid < hi:
                yield mid
            yield hi


def common(data, distances, cutoff=None):
    groups = []
    for d in distances:
        for s in SOURCES:
            groups.append(
                {
                    t
                    for (axis, source, dd, t), (x, y, ok) in data.items()
                    if axis == "reciprocal"
                    and source == s
                    and dd == d
                    and ok
                    and (cutoff is None or x < cutoff)
                    and all(
                        data.get((a, s, d, t), (None, None, False))[2] for a in AXES
                    )
                }
            )
    return sorted(set.intersection(*groups))


def slope(data, axis, source, d, times):
    xy = [data[axis, source, d, t][:2] for t in times]
    den = math.fsum(x * x for x, y in xy)
    return math.fsum(x * y for x, y in xy) / den if den else None


def evaluate(data, times, distances):
    if len(times) < 5:
        return None
    result = {}
    for axis in AXES:
        values = {}
        for d in distances:
            v = [slope(data, axis, s, d, times) for s in SOURCES]
            if any(x is None for x in v):
                raise ValueError("zero fit denominator")
            mean = math.fsum(v[1:]) / 3
            values[d] = dict(
                zip(SOURCES, v), mean=mean, delta=mean - v[0], relative=mean / v[0] - 1
            )
        result[axis] = values
    return result


def limits(values):
    return [min(values), max(values)] if values else None


def summarize(data, bounds=None):
    xs = [x for (a, s, d, t), (x, y, ok) in data.items() if a == "reciprocal" and ok]
    candidates = list(probes(bounds, xs)) if bounds is not None else [None]
    output = {}
    for label, ds in [
        *(("d" + str(d), (d,)) for d in DS),
        ("endpoints", (13, 15)),
        ("all", DS),
    ]:
        sets = sorted({tuple(common(data, ds, c)) for c in candidates})
        valid = [(ts, evaluate(data, ts, ds)) for ts in sets if len(ts) >= 5]
        entry = dict(
            n=limits([len(ts) for ts in sets]),
            insufficient=any(len(ts) < 5 for ts in sets),
            # All possible selected epochs, compact and independently replayable.
            epoch_sets=[list(ts) for ts in sets],
            fits={},
        )
        for axis in AXES:
            rows = {}
            for d in ds:
                rows[str(d)] = {
                    key: limits([r[axis][d][key] for ts, r in valid])
                    for key in (*SOURCES, "mean", "delta", "relative")
                }
            entry["fits"][axis] = rows
            if label in ("endpoints", "all"):
                changes = []
                for ts, r in valid:
                    a, b = r[axis][13], r[axis][15]
                    p, local = b["paper"] / a["paper"] - 1, b["mean"] / a["mean"] - 1
                    changes.append(
                        dict(
                            paper_change=p,
                            local_change=local,
                            change_delta=local - p,
                            paper_absolute=b["paper"] - a["paper"],
                            local_absolute=b["mean"] - a["mean"],
                            absolute_delta=(b["mean"] - a["mean"])
                            - (b["paper"] - a["paper"]),
                            same_direction=p * local > 0,
                            resolved=p * local > 0
                            and all(
                                abs(r[axis][d]["relative"]) <= 0.1 for d in (13, 15)
                            ),
                        )
                    )
                entry.setdefault("changes", {})[axis] = {
                    k: limits([v[k] for v in changes])
                    for k in (
                        "paper_change",
                        "local_change",
                        "change_delta",
                        "paper_absolute",
                        "local_absolute",
                        "absolute_delta",
                    )
                }
                entry["changes"][axis].update(
                    any_same_direction=any(v["same_direction"] for v in changes),
                    all_same_direction=bool(changes)
                    and all(v["same_direction"] for v in changes),
                    any_resolved=any(v["resolved"] for v in changes),
                    all_resolved=bool(changes) and all(v["resolved"] for v in changes),
                )
        output[label] = entry
    return output


def analyze():
    paths = [CUT, BASE / "centres.csv", BASE / "extended/centres.csv"]
    cut = json.loads(CUT.read_text())
    data = load(paths[1])
    ranges = {str(t): intervals(cut, t) for t in (0.1, 0.01)}
    result = dict(
        paper_reproduced=False,
        new_train_shots=0,
        new_eval_shots=0,
        interval_convention="(a,b]: a<c<=b; strict reciprocal x<c",
        compatible_intervals=ranges,
        transfer={k: summarize(data, b) for k, b in ranges.items()},
        extended_fixed=summarize(load(paths[2])),
        inputs={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in paths
        },
    )
    rows = []
    for mode, summary in [
        *(("transfer_" + k, v) for k, v in result["transfer"].items()),
        ("extended_fixed", result["extended_fixed"]),
    ]:
        for scope, entry in summary.items():
            for axis, fits in entry["fits"].items():
                for d, values in fits.items():
                    row = dict(
                        mode=mode,
                        scope=scope,
                        axis=axis,
                        d=d,
                        n_min=entry["n"][0],
                        n_max=entry["n"][1],
                        insufficient=entry["insufficient"],
                    )
                    for k, v in values.items():
                        row[k + "_min"], row[k + "_max"] = v or ("", "")
                    rows.append(row)
    # CSV holds per-distance fits; JSON holds joint endpoint comparisons.
    for summary in [*result["transfer"].values(), result["extended_fixed"]]:
        for label, entry in summary.items():
            if label.startswith("d"):
                del entry["fits"]
            elif label == "all":
                entry["fits"] = {
                    a: {d: v for d, v in fits.items() if d in ("13", "15")}
                    for a, fits in entry["fits"].items()
                }
        if summary["all"] == summary["endpoints"]:
            summary["all"] = {"same_as": "endpoints"}
    rows = [r for r in rows if r["scope"].startswith("d")]

    def compact(obj):
        if isinstance(obj, float):
            return round(obj, 10)
        if isinstance(obj, dict):
            return {k: compact(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [compact(v) for v in obj]
        return obj

    # Only derived summaries are rounded; cutoff endpoints remain unrounded.
    for key in ("transfer", "extended_fixed"):
        result[key] = compact(result[key])
    return result, [compact(r) for r in rows]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    result, rows = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        + "\n"
    )
    with (args.output.parent / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
