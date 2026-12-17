"""Invert AtomFlow Fig. 8 arrivals under shared stamps and FIFO constraints."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKETS = ROOT / "results/atomflow-packets-20261217/comparison.csv"
INPUT = ROOT / "results/atomflow-timeline-20261215/inputs.json"
MODELS = {"slow": (800.0, 0.054), "fast": (120.0, 0.55)}
T0, DELTA = 4.222, 0.7745


def load():
    with PACKETS.open(newline="", encoding="utf-8") as f:
        packets = list(csv.DictReader(f))
    data = json.loads(INPUT.read_text(encoding="utf-8"))
    moves, chart = data["moves"], data["chart"]
    if len(packets) != 22 or len(moves) != 22:
        raise ValueError("Expected 22 packet/move pairs")
    stamps = [int(x["stamp"]) for x in packets]
    if stamps[0] != 2 or any(a > b for a, b in zip(stamps, stamps[1:])):
        raise ValueError("Stamps must be ordered")
    if any(float(p["shown_ms"]) != m[0] for p, m in zip(packets, moves)):
        raise ValueError("Packet and timeline arrivals disagree")
    ticks = chart["ticks"]
    scale = (ticks[-1] - ticks[0]) / 35
    if len(ticks) != 8:
        raise ValueError("Expected eight figure ticks")
    return packets, moves, chart, scale


def fixed_arrivals(stamps):
    return [T0 + (int(stamp) - 2) * DELTA for stamp in stamps]


def replay(arrivals, moves, overhead, speed):
    starts, ends, finish = [], [], -math.inf
    for arrival, move in zip(arrivals, moves):
        start = max(arrival, finish)
        finish = start + (overhead + move[1] / speed) / 1000
        starts.append(start)
        ends.append(finish)
    return starts, ends


def boundaries(arrivals, moves, chart, scale, tag):
    result = []
    for name in ("generation", "slow", "fast"):
        if name == "generation":
            ends = arrivals
            times = [(None, t) for t in ends]
        else:
            times = list(zip(*replay(arrivals, moves, *MODELS[name])))
        for i, ((start, end), pixels) in enumerate(zip(times, chart[name])):
            for edge, px, t in (("start", pixels[0], start), ("end", pixels[1], end)):
                if t is None:
                    continue
                fig = (px - chart["ticks"][0]) / scale
                dp = (t - fig) * scale
                anchor = int(name == "generation" and i == 0)
                result.append(
                    dict(
                        condition=tag,
                        series=name,
                        move=i + 1,
                        stamp_index=i,
                        edge=edge,
                        pixel=px,
                        figure_ms=fig,
                        predicted_ms=t,
                        delta_ms=t - fig,
                        delta_px=dp,
                        anchor=anchor,
                        within_1px=int(abs(dp) <= 1 + 1e-10),
                    )
                )
    return result


def solve(packets, moves, chart, scale):
    stamps = [int(p["stamp"]) for p in packets]
    fixed = fixed_arrivals(stamps)
    # This generation edge alone gives a rigorous lower bound on max shift.
    lower, upper_by_stamp = {}, {}
    for j, stamp in enumerate(stamps[1:], 1):
        pixel = chart["generation"][j][1] - chart["ticks"][0]
        lower[stamp] = max(lower.get(stamp, -math.inf), (pixel - 1) / scale)
        upper_by_stamp[stamp] = min(
            upper_by_stamp.get(stamp, math.inf), (pixel + 1) / scale
        )
        if lower[stamp] > upper_by_stamp[stamp]:
            raise ValueError("shared stamp has inconsistent generation edges")
    witness = [
        min(max(t, lower.get(stamp, -math.inf)), upper_by_stamp.get(stamp, math.inf))
        for t, stamp in zip(fixed, stamps)
    ]
    if witness[0] != fixed[0]:
        raise ValueError("first arrival is fixed")
    i = max(range(len(fixed)), key=lambda j: abs(fixed[j] - witness[j]))
    upper = witness[i]
    required = abs(fixed[i] - upper)
    if any(a > b for a, b in zip(witness, witness[1:])):
        raise ValueError("Optimal witness violates stamp order")
    rows = boundaries(witness, moves, chart, scale, "minimum_shift_witness")
    if any(not r["within_1px"] for r in rows if not r["anchor"]):
        raise ValueError("Single-boundary lower-bound witness fails another edge")
    return fixed, witness, required, upper, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    packets, moves, chart, scale = load()
    fixed, witness, optimum, witness_arrival, witness_rows = solve(
        packets, moves, chart, scale
    )
    actual = [float(p["shown_ms"]) for p in packets]
    baseline_rows = boundaries(fixed, moves, chart, scale, "fixed_interval_baseline")
    actual_rows = boundaries(
        actual, moves, chart, scale, "saved_actual_arrival_baseline"
    )
    scored = [r for r in witness_rows if not r["anchor"]]
    i = max(range(len(fixed)), key=lambda j: abs(fixed[j] - witness[j]))
    stamps = [int(p["stamp"]) for p in packets]
    shift_rows = [
        {
            "packet": i + 1,
            "stamp": int(packets[i]["stamp"]),
            "fixed_ms": fixed[i],
            "witness_ms": witness[i],
            "shift_ms": witness[i] - fixed[i],
        }
        for i in range(22)
    ]
    failed = [r for r in baseline_rows if not r["anchor"] and not r["within_1px"]]
    metrics = {
        "paper_reproduced": False,
        "scope": "Fig. 8 arrival-time inverse witness under the fixed original FIFO models",
        "criterion": {
            "figure_tolerance_px": 1,
            "generation_anchor_excluded": True,
            "shared_equal_stamps": True,
            "ordered_arrivals": True,
        },
        "optimum": {
            "uniform_max_abs_shift_ms": optimum,
            "uniform_max_abs_shift_us": optimum * 1000,
            "lower_bound_from": {
                "series": "generation",
                "packet": i + 1,
                "stamp": stamps[i],
                "fixed_arrival_ms": fixed[i],
                "largest_accepted_arrival_ms": witness_arrival,
                "required_earlier_shift_ms": optimum,
            },
            "witness": shift_rows,
            "witness_boundaries_passed": len(scored),
            "witness_boundaries_total": len(scored),
            "witness_max_abs_error_px": max(abs(r["delta_px"]) for r in scored),
        },
        "fixed_interval_baseline": {
            "passed": sum(r["within_1px"] for r in baseline_rows if not r["anchor"]),
            "scored": sum(not r["anchor"] for r in baseline_rows),
            "must_change_stamps": sorted(
                {stamps[j] for j, t in enumerate(witness) if t != fixed[j]}
            ),
            "failed_edges": [
                {
                    "series": r["series"],
                    "packet": r["move"],
                    "stamp": stamps[r["stamp_index"]],
                    "edge": r["edge"],
                    "error_px": r["delta_px"],
                }
                for r in failed
            ],
        },
        "saved_actual_arrival_baseline": {
            "passed": sum(r["within_1px"] for r in actual_rows if not r["anchor"]),
            "scored": sum(not r["anchor"] for r in actual_rows),
            "max_abs_error_px": max(
                abs(r["delta_px"]) for r in actual_rows if not r["anchor"]
            ),
        },
        "model": {
            "t0_ms": T0,
            "fixed_interval_ms": DELTA,
            "slow_transfer_us": 800,
            "slow_speed_um_per_us": 0.054,
            "fast_transfer_us": 120,
            "fast_speed_um_per_us": 0.55,
            "grid_spacing_um": 4,
            "distance_um": sum(m[1] for m in moves),
            "pixels_per_ms": scale,
        },
        "limitations": [
            "The witness is an image-constrained mathematical schedule, not measured hardware timing.",
            "Single digitized trajectory; chart pixel quantization and unmodeled delays remain.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    fields = list((witness_rows + baseline_rows + actual_rows)[0])
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(witness_rows + baseline_rows + actual_rows)


if __name__ == "__main__":
    main()
