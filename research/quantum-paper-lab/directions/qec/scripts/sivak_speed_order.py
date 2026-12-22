#!/usr/bin/env python3
"""Compare Fig. 5c speed ordering by parameter count using archived points only."""
import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DEFAULT_POINTS = HERE / "results/sivak-sensitivity-20261219/points.csv"
DEFAULT_PAPER = HERE / "results/rl-qec-scaling-20261213/fig5c.csv"
DISTANCES = (3, 5, 7)
PARAMETERS = (1, 10, 30)


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def fit(rows):
    rows = [(float(r["x"]), float(r["y"])) for r in rows]
    if not rows or sum(x*x for x, _ in rows) == 0:
        raise ValueError("No usable slope points")
    return sum(x*y for x, y in rows) / sum(x*x for x, _ in rows)


def truth(value):
    return str(value).lower() in ("true", "1", "yes")


def paper_points(paper, axis, reference):
    """Clip using the original x and visibility, but take differences before filtering."""
    if axis == "reciprocal":
        return [r for r in paper if truth(r["visible"]) and 0 < float(r["x"]) < 1]
    if axis != "eq8":
        raise ValueError("Unknown coordinate system")
    out = []
    for p in PARAMETERS:
        for d in DISTANCES:
            rows = [r for r in paper if int(r["P"]) == p and int(r["d"]) == d]
            if [int(r["index"]) for r in rows] != list(range(len(rows))) or len(rows) < 3:
                raise ValueError("Incomplete or reordered reference")
            x = [float(r["x"]) for r in rows]
            if p == 30:
                # Fig. 5c omits early steps. Use the preceding Fig. 5b value at this distance.
                prev, = [r for r in reference if int(r["d"]) == d and int(r["epoch"]) == 5*(d-3)]
                x.insert(0, (float(prev["ler"])/float(prev["floor"]))**(2/(d+1))-1)
            u = [v/(1+v) for v in x]
            # -100 times the first derivative with second-order accuracy on the ten-epoch grid.
            y = [5*(3*u[0]-4*u[1]+u[2])]
            y.extend(5*(a-b) for a,b in zip(u, u[2:]))
            y.append(-5*(3*u[-1]-4*u[-2]+u[-3]))
            for r, xx, yy in zip(rows, u[-len(rows):], y[-len(rows):]):
                if truth(r["visible"]) and 0 < float(r["x"]) < 1:
                    out.append(dict(r, x=xx, y=yy))
    return out


def calculate(points, paper, axis, reference=None):
    """Fit each distance and refit the pooled point cloud after leaving out a distance."""
    raw = paper
    paper = paper_points(raw, axis, reference)
    def selected(rows):
        return [r for r in rows if r["axis"] == axis and truth(r["eligible"])]

    results = {"axis": axis, "distances": [], "merged": [], "leave_one_distance_out": []}
    red = {p: float(next(r["red_slope"] for r in raw if int(r["P"]) == p))
           for p in PARAMETERS}
    for d in DISTANCES:
        row = {"distance": d, "models": []}
        for p in PARAMETERS:
            paper_rows = [r for r in paper if int(r["P"]) == p and int(r["d"]) == d
                          and truth(r["visible"])]
            model = "pilot"
            found = selected([r for r in points if int(r["P"]) == p and int(r["d"]) == d
                              and r["model"] == model])
            row["models"].append({"P": p, "model": model, "n": len(found), "slope": fit(found),
                                  "paper_scatter_slope": fit(paper_rows)})
        results["distances"].append(row)
    for p in PARAMETERS:
        model = "pilot"
        group = selected([r for r in points if int(r["P"]) == p and int(r["d"]) in DISTANCES
                          and r["model"] == model])
        paper_rows = [r for r in paper if int(r["P"]) == p and int(r["d"]) in DISTANCES
                      and truth(r["visible"])]
        results["merged"].append({"P": p, "model": model, "n": len(group), "slope": fit(group),
                                  "paper_scatter_slope": fit(paper_rows),
                                  "red_line_slope": red[p] if axis == "reciprocal" else None})
        for omitted in DISTANCES:
            subset = selected([r for r in points if int(r["P"]) == p and int(r["d"]) in DISTANCES
                               and int(r["d"]) != omitted and r["model"] == model])
            ref_subset = [r for r in paper_rows if int(r["d"]) != omitted]
            results["leave_one_distance_out"].append({"P": p, "omitted_distance": omitted,
                                                       "n": len(subset), "slope": fit(subset),
                                                       "paper_scatter_slope": fit(ref_subset)})
    merged = {r["P"]: r["slope"] for r in results["merged"]}
    results["ordering"] = {"strictly_slower_with_more_parameters": all(
        merged[a] > merged[b] for a, b in zip(PARAMETERS, PARAMETERS[1:])),
        "adjacent_differences": [merged[a] - merged[b] for a, b in zip(PARAMETERS, PARAMETERS[1:])]}
    for key in ("slope", "paper_scatter_slope"):
        groups = [r["models"] for r in results["distances"]]
        deleted = [[r for r in results["leave_one_distance_out"] if r["omitted_distance"] == d]
                   for d in DISTANCES]
        def decreases(rows):
            return all(a[key] > b[key] for a, b in zip(rows, rows[1:]))
        results["ordering"][key] = dict(per_distance=[decreases(r) for r in groups],
                                        after_deletion=[decreases(r) for r in deleted])
    return results


def fixed_comparison(points, axis):
    """Separate sensitivity setting. Only P=1 and P=10 have matching runs."""
    data = [r for r in points if r["model"] == "fixed" and r["axis"] == axis and truth(r["eligible"])]
    rows = []
    for d in DISTANCES:
        for omit in (False, True):
            subset = [r for r in data if (int(r["d"]) == d) != omit]
            slopes = [fit([r for r in subset if int(r["P"]) == p]) for p in (1, 10)]
            rows.append(dict(distance=d, omitted=omit, p1=slopes[0], p10=slopes[1],
                             slower_at_p10=slopes[1] < slopes[0]))
    return rows


def analyze(points_path=DEFAULT_POINTS, paper_path=DEFAULT_PAPER):
    points, paper = read_csv(points_path), read_csv(paper_path)
    reference = read_csv(Path(paper_path).with_name("fig5b.csv"))
    return {"sources": {"points": Path(points_path).name, "paper_scatter": Path(paper_path).name, "previous": "fig5b.csv"},
            "parameters": list(PARAMETERS), "distances": list(DISTANCES),
            "axes": [calculate(points, paper, axis, reference) for axis in ("reciprocal", "eq8")],
            "fixed": {axis: fixed_comparison(points, axis) for axis in ("reciprocal", "eq8")},
            "limitations": ["三档 P 均使用归档 pilot 轨迹；其超参数和初值仍不是作者原始完整配置。",
                            "原图红线只与倒数坐标比较，式 (8) 先换横坐标再重算纵轴。",
                            "点级资格沿用归档 eligible 标记；不确定的作者设置未作补推。"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--points", type=Path, default=DEFAULT_POINTS)
    parser.add_argument("--paper", type=Path, default=DEFAULT_PAPER)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(analyze(args.points, args.paper), indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")


if __name__ == "__main__":
    main()
