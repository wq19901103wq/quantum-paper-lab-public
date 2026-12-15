"""Offline Fig.7 inversion, interval sensitivity and Table I comparison."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path

import mek_leading as model

DATA = model.DATA
HALF_WIDTH = 2.6705
QUANTUM = .0005
MENUS = {"mixed": ["", *model.SEQ_ORDER], "pure_B": ["", "B", "BB", "BBB"]}


def invert(value, axis, origin=None, span=None):
    if axis == "cost":
        return 10 ** (((329.814 if origin is None else origin) - value) * 3 /
                     (264.527 if span is None else span))
    return 10 ** (-2 - (value - (98.647 if origin is None else origin)) * 22 /
                 (470.026 if span is None else span))


def interval(value, axis, radius=QUANTUM, calibration=False):
    origin, span = (329.814, 264.527) if axis == "cost" else (98.647, 470.026)
    offsets = [-QUANTUM, QUANTUM] if calibration else [0]
    spans = [-.001, .001] if calibration else [0]
    vals = [invert(value + d, axis, origin + o, span + s)
            for d, o, s in itertools.product([-radius, radius], offsets, spans)]
    return [min(vals), max(vals)]


def overlap(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1])


def error_bin(e):
    e = float(e)
    decade = 10 ** math.floor(math.log10(e))
    lower = .95 * e if abs(e / decade - 1) < 1e-12 else e - decade / 2
    return [lower, e + decade / 2]


def ratio_interval(a, b):
    return [a[0] / b[1], a[1] / b[0]]


def collect():
    raw = json.loads((DATA / "reference.json").read_text())["DistPlot"]
    paper = model.load_paper()
    rows = []
    for mode, segments in raw.items():
        for i, (segment, seq) in enumerate(zip(segments, MENUS[mode], strict=True)):
            start, end, y = segment
            coords = {"cost": (y, QUANTUM)}
            if i + 1 < len(segments):
                next_start = segments[i+1][0]
                coords["error"] = ((end + next_start) / 2,
                                   QUANTUM + abs(next_start - end) / 2)
            for axis, (coord, radius) in coords.items():
                value = invert(coord, axis)
                fixed = interval(coord, axis, radius)
                cal = interval(coord, axis, radius, True)
                visual = interval(coord, axis, HALF_WIDTH, True)
                for variant in ("exact", "lead"):
                    error, cost = model.schedule(seq, variant, variant)
                    sim = float(cost if axis == "cost" else error)
                    scale = 264.527 / 3 if axis == "cost" else 470.026 / 22
                    delta_pt = math.log10(sim / value) * scale * (1 if axis == "cost" else -1)
                    table = paper.get(seq)
                    printed = float(table["paper_" + axis]) if table else None
                    allowed = ([printed - .05, printed + .05] if axis == "cost"
                               else error_bin(printed)) if table else None
                    rows.append(dict(mode=mode, sequence=seq or "none", axis=axis,
                                     variant=variant, coordinate=coord, radius_pt=radius,
                                     figure=value, coordinate_lo=fixed[0], coordinate_hi=fixed[1],
                                     calibrated_lo=cal[0], calibrated_hi=cal[1],
                                     simulation=sim, simulation_minus_figure=sim-value,
                                     delta_pt=delta_pt, coordinate_ok=fixed[0] <= sim <= fixed[1],
                                     calibrated_ok=cal[0] <= sim <= cal[1],
                                     linewidth_ok=abs(delta_pt) <= HALF_WIDTH,
                                     paper=printed,
                                     figure_minus_paper=value-printed if table else None,
                                     simulation_minus_paper=sim-printed if table else None,
                                     table_coordinate_compatible=overlap(fixed, allowed) if table else None,
                                     table_calibrated_compatible=overlap(cal, allowed) if table else None,
                                     table_linewidth_compatible=overlap(visual, allowed) if table else None))
    return rows


def analyze(rows):
    table_rows = []
    for seq in model.SEQ_ORDER:
        entries = {r["axis"]: r for r in rows if r["mode"] == "mixed"
                   and r["sequence"] == seq and r["variant"] == "exact"}
        p = model.load_paper()[seq]
        rec = {"sequence": seq}
        for axis in ("cost", "error"):
            r = entries.get(axis)
            rec[axis] = None if r is None else {
                k: r[k] for k in ("figure", "calibrated_lo", "calibrated_hi", "paper",
                                  "figure_minus_paper", "table_calibrated_compatible",
                                  "table_linewidth_compatible")}
        # For observed boundaries the shortest pure-B choice is also checked
        # over the whole error interval; no simulated substitution for missing data.
        err = entries.get("error")
        factor = None
        if err:
            candidates = []
            for target in (err["calibrated_lo"], err["calibrated_hi"]):
                for b in ("B", "BB", "BBB"):
                    br = next(r for r in rows if r["mode"] == "pure_B"
                              and r["sequence"] == b and r["axis"] == "error"
                              and r["variant"] == "exact") if b != "BBB" else None
                    # same-sequence equality is known even if coordinate intervals overlap
                    if seq == b or (br and br["calibrated_hi"] <= target) or b == "BBB":
                        candidates.append(b)
                        break
            candidates = sorted(set(candidates))
            bounds = []
            for b in candidates:
                bc = next(r for r in rows if r["mode"] == "pure_B"
                          and r["sequence"] == b and r["axis"] == "cost"
                          and r["variant"] == "exact")
                c = entries["cost"]
                bounds.append(ratio_interval([bc["calibrated_lo"], bc["calibrated_hi"]],
                                             [c["calibrated_lo"], c["calibrated_hi"]]))
            factor = [min(v[0] for v in bounds), max(v[1] for v in bounds)]
            if seq in candidates and len(candidates) == 1:
                factor = [1., 1.]
            printed = float(p["paper_factor"])
            tol = float(model.half_unit(p["paper_factor"]))
            rec["factor"] = {"interval": factor, "paper": printed,
                             "compatible": overlap(factor, [printed-tol, printed+tol]),
                             "baselines": candidates}
        if factor is None:
            c = entries["cost"]
            bc = next(r for r in rows if r["mode"] == "pure_B"
                      and r["sequence"] == "BBB" and r["axis"] == "cost"
                      and r["variant"] == "exact")
            bounds = ratio_interval([bc["calibrated_lo"], bc["calibrated_hi"]],
                                    [c["calibrated_lo"], c["calibrated_hi"]])
            printed = float(p["paper_factor"])
            tol = float(model.half_unit(p["paper_factor"]))
            rec["factor"] = {"interval": bounds, "paper": printed,
                             "compatible": overlap(bounds, [printed-tol, printed+tol]),
                             "baselines": ["BBB"]}
        rec["factor"]["baseline_scope"] = (
            "BBB boundary cropped: baseline sufficiency conditional on model/Table I"
            if "BBB" in rec["factor"]["baselines"] else
            "baseline ordering resolved by figure boundaries")
        table_rows.append(rec)
    summary = {}
    for v, axis in itertools.product(("exact", "lead"), ("cost", "error")):
        selected = [r for r in rows if r["variant"] == v and r["axis"] == axis]
        summary[v + "_" + axis] = {
            "count": len(selected),
            **{key: sum(r[key] for r in selected)
               for key in ("coordinate_ok", "calibrated_ok", "linewidth_ok")},
            "max_abs_delta_pt": max(abs(r["delta_pt"]) for r in selected)}
    # Secondary archived CSV comparison; it never supplies inversion inputs.
    with (DATA / "figure7.csv").open(newline="") as stream:
        archived = list(csv.DictReader(stream))
    differences = []
    for r in rows:
        if r["variant"] != "exact":
            continue
        a = next(a for a in archived if a["mode"] == r["mode"]
                 and a["sequence"] == r["sequence"])
        key = "paper_cost" if r["axis"] == "cost" else "paper_switch"
        differences.append(abs(float(a[key]) - r["figure"]) / r["figure"])
    return {"source": "arXiv:1204.4221v1 III–V, Table I, Fig.7 / DistPlot",
            "input_sha256": {f: hashlib.sha256((DATA/f).read_bytes()).hexdigest()
                             for f in ("reference.json", "figure7.csv", "table1.csv")},
            "interval_scope": "Conditional on archived calibration; corner envelope is sensitivity, not confidence.",
            "summary": summary, "table": table_rows,
            "archive_csv_max_relative_difference": max(differences),
            "missing_figure_errors": ["BAAA", "BBB"],
            "status": "partial reproduction unchanged; figure compatibility does not prove shared generator"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--outdir", type=Path)
    dest.add_argument("--output", type=Path, help="Path to metrics.json")
    args = parser.parse_args()
    if args.output:
        args.outdir = args.output.parent
    rows = collect()
    metrics = analyze(rows)
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.output or args.outdir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    with (args.outdir / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
