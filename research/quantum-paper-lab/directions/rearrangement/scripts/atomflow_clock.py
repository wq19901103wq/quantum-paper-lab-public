"""Exact shared packet-period interval for the digitized AtomFlow Fig. 8."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKETS = ROOT / "results/atomflow-packets-20261217/comparison.csv"
INPUT = ROOT / "results/atomflow-timeline-20261215/inputs.json"
T0, ORIGINAL = 4.222, 0.7745
MODELS = {"slow": (800.0, 0.054), "fast": (120.0, 0.55)}


def load():
    with PACKETS.open(newline="", encoding="utf-8") as f:
        packets = list(csv.DictReader(f))
    data = json.loads(INPUT.read_text(encoding="utf-8"))
    moves, chart = data["moves"], data["chart"]
    if len(packets) != 22 or len(moves) != 22:
        raise ValueError("expected 22 packet rows and moves")
    stamps = [int(p["stamp"]) for p in packets]
    if stamps[0] != 2 or any(a > b for a, b in zip(stamps, stamps[1:])):
        raise ValueError("packet stamps must be ordered from anchor 2")
    if any(
        int(p["move"]) != i + 1
        or float(p["shown_ms"]) != moves[i][0]
        or int(p["discard"]) != moves[i][2]
        for i, p in enumerate(packets)
    ):
        raise ValueError("packet and timeline records disagree")
    ticks = chart["ticks"]
    if len(ticks) != 8:
        raise ValueError("expected eight x-axis ticks")
    scale = (ticks[-1] - ticks[0]) / 35
    if (
        any(abs(px - ticks[0] - 5 * i * scale) > 1 for i, px in enumerate(ticks))
        or stamps[-1] - stamps[0] != 27
        or moves[0][0] != T0
    ):
        raise ValueError("inconsistent scale, time anchor, or number of periods")
    return packets, moves, chart, scale


def exact_interval(packets, moves, chart, scale):
    stamps = [int(p["stamp"]) for p in packets]
    arrivals = [(T0, s - 2) for s in stamps]
    edges = []
    # For FIFO, max(arrival, previous finish)+service distributes over max.
    for name in ("generation", "slow", "fast"):
        finish = None
        overhead, speed = MODELS.get(name, (0, 1))
        for i, (stamp, move) in enumerate(zip(stamps, moves)):
            if name == "generation":
                forms = [arrivals[i]]
                target_edges = [("end", chart[name][i][1], forms)]
            else:
                service = (overhead + move[1] / speed) / 1000
                previous = [] if finish is None else finish
                startforms = [arrivals[i]] + previous
                finish = [(a + service, b) for a, b in startforms]
                target_edges = [
                    ("start", chart[name][i][0], startforms),
                    ("end", chart[name][i][1], finish),
                ]
            for edge, px, edge_forms in target_edges:
                if name == "generation" and i == 0:
                    continue
                center = (px - chart["ticks"][0]) / scale
                edges.append(
                    (
                        name,
                        i + 1,
                        stamp,
                        edge,
                        center - 1 / scale,
                        center + 1 / scale,
                        edge_forms,
                    )
                )
    lower, upper = 0.0, math.inf
    limiting_low, limiting_high = None, None
    constraints = []
    for name, packet, stamp, edge, lo, hi, forms in edges:
        # max(lines) >= lo is a union; because all slopes are nonnegative,
        # its first feasible point is the earliest line crossing.
        crossings = [
            (-math.inf if b == 0 and a >= lo else (lo - a) / b if b > 0 else math.inf)
            for a, b in forms
        ]
        edge_low = max(0.0, min(crossings))
        # max(lines) <= hi requires every affine piece <= hi.
        caps = [
            (hi - a) / b if b > 0 else (math.inf if a <= hi else -math.inf)
            for a, b in forms
        ]
        edge_high = min(caps)
        constraints.append(
            {
                "series": name,
                "packet": packet,
                "stamp": stamp,
                "edge": edge,
                "lower_ms": lo,
                "upper_ms": hi,
                "edge_min_period_ms": edge_low if math.isfinite(edge_low) else 0.0,
                "edge_max_period_ms": edge_high if math.isfinite(edge_high) else None,
            }
        )
        if edge_low > lower:
            lower, limiting_low = edge_low, constraints[-1]
        if edge_high < upper:
            upper, limiting_high = edge_high, constraints[-1]
    return lower, upper, limiting_low, limiting_high, constraints


def replay(arrivals, moves, overhead, speed):
    starts, ends, finish = [], [], -math.inf
    for arrival, move in zip(arrivals, moves):
        start = max(arrival, finish)
        finish = start + (overhead + move[1] / speed) / 1000
        starts.append(start)
        ends.append(finish)
    return starts, ends


def evaluate(arrivals, moves, chart, scale, label, stamps):
    rows = []
    for name in ("generation", "slow", "fast"):
        if name == "generation":
            series = [(None, t) for t in arrivals]
        else:
            series = list(zip(*replay(arrivals, moves, *MODELS[name])))
        for i, ((start, end), bounds) in enumerate(zip(series, chart[name])):
            for edge, px, t in (("start", bounds[0], start), ("end", bounds[1], end)):
                if t is None or (name == "generation" and i == 0):
                    continue
                target = (px - chart["ticks"][0]) / scale
                err = (t - target) * scale
                rows.append(
                    {
                        "condition": label,
                        "series": name,
                        "packet": i + 1,
                        "stamp": stamps[i],
                        "edge": edge,
                        "figure_ms": target,
                        "model_ms": t,
                        "error_px": err,
                        "within_1px": int(abs(err) <= 1 + 1e-10),
                    }
                )
    return rows


def summarize(rows):
    out = {}
    for name in ("generation", "slow", "fast"):
        group = [r for r in rows if r["series"] == name]
        out[name] = {
            "scored_boundaries": len(group),
            "within_1px": sum(r["within_1px"] for r in group),
            "max_abs_error_px": max(abs(r["error_px"]) for r in group),
        }
    return out


def finite_json(value):
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {k: finite_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [finite_json(v) for v in value]
    return value


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    packets, moves, chart, scale = load()
    low, high, low_edge, high_edge, constraints = exact_interval(
        packets, moves, chart, scale
    )
    stamps = [int(p["stamp"]) for p in packets]
    fitted = [T0 + (s - 2) * ORIGINAL for s in stamps]
    # Independent timing estimate uses the author's recorded first/last elapsed
    # endpoints over 27 intervals; no figure coordinates enter this estimate.
    author_times = [float(p["shown_ms"]) for p in packets]
    estimate = (author_times[-1] - author_times[0]) / 27
    estimates = [T0 + (s - 2) * estimate for s in stamps]
    actual = author_times
    scenarios = [
        ("original_0.7745", fitted),
        ("endpoint_estimate", estimates),
        ("saved_actual_arrivals", actual),
    ]
    allrows = []
    results = {}
    for tag, arrivals in scenarios:
        rows = evaluate(arrivals, moves, chart, scale, tag, stamps)
        for r in rows:
            r["included_without_generation_anchors"] = not (
                r["series"] == "generation" and r["packet"] == len(stamps)
            )
        held_out = [r for r in rows if r["included_without_generation_anchors"]]
        allrows += rows
        results[tag] = {
            "period_ms": ORIGINAL
            if tag == "original_0.7745"
            else estimate
            if tag == "endpoint_estimate"
            else None,
            "groups": summarize(rows),
            "excluding_both_generation_anchors": {
                "groups": summarize(held_out),
                "passed": sum(r["within_1px"] for r in held_out),
                "scored": len(held_out),
            },
            "passed": sum(r["within_1px"] for r in rows),
            "scored": len(rows),
        }
    results["endpoint_estimate"]["source_endpoints_ms"] = [
        author_times[0],
        author_times[-1],
    ]
    results["endpoint_estimate"]["divisor"] = 27
    results["endpoint_estimate"]["difference_from_original_ms"] = estimate - ORIGINAL
    results["fixed_t0_ms"] = T0
    metrics = {
        "paper_reproduced": False,
        "scope": "single Fig. 8 coordinate-constrained inverse diagnostic; not Table I",
        "inputs": [
            "results/atomflow-packets-20261217/comparison.csv",
            "results/atomflow-timeline-20261215/inputs.json",
        ],
        "model": {
            "first_time_ms": T0,
            "fixed_first_stamp": 2,
            "original_period_ms": ORIGINAL,
            "pixels_per_ms": scale,
            "slow_transfer_us": 800,
            "slow_speed_um_per_us": 0.054,
            "fast_transfer_us": 120,
            "fast_speed_um_per_us": 0.55,
            "distance_sum_um": sum(m[1] for m in moves),
            "tolerance_px": 1,
        },
        "constraint_count": len(constraints),
        "complete_feasible_period_interval_ms": [
            low,
            high if math.isfinite(high) else None,
        ]
        if low <= high
        else None,
        "conflict": None
        if low <= high
        else {
            "minimum_required_ms": low,
            "maximum_allowed_ms": high if math.isfinite(high) else None,
            "lower_constraint": low_edge,
            "upper_constraint": high_edge,
        },
        "limiting_constraints": {"lower": low_edge, "upper": high_edge},
        "conditions": results,
        "inverse_interpretation": "interval fits digitized image coordinates under fixed t0/FIFO; not a measured device period",
        "limitations": [
            "one image-digitized trajectory and pixel quantization",
            "author endpoint slope is a separate rough estimate, not an independent repeated timing study",
            "Table I uses ten-run measured latency and is not assessed here",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(finite_json(metrics), ensure_ascii=False, indent=2, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    fields = [
        "condition",
        "series",
        "packet",
        "stamp",
        "edge",
        "figure_ms",
        "model_ms",
        "error_px",
        "within_1px",
        "included_without_generation_anchors",
    ]
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(allrows)


if __name__ == "__main__":
    main()
