"""Fixed clock-count hypotheses for QRM; not an HLS implementation."""

import argparse
import csv
import itertools
import json
import math
from pathlib import Path

WIDTHS = (10, 30, 50, 70, 90)
CPU_Y = (151.771784, 231.650111, 312.636174, 363.388484, 401.865671)
FPGA_Y = (80.590945, 80.857115, 89.59766, 108.965424, 122.939336)
TEXT = {10: 0.8, 50: 1.0, 90: 1.9}
SPEED = {50: 54, 90: 134}
CLOCK_US = 0.004


def decode(y):
    return 10 ** ((y - 90.0478) / 128.36428)


def graph_interval(y):
    return [decode(y - 2), decode(y + 2)]


def integer_cycles(interval):
    return [
        math.ceil(interval[0] / CLOCK_US - 1e-9),
        math.floor(interval[1] / CLOCK_US + 1e-9),
    ]


def intersect(intervals):
    pairs = list(intervals)
    lo = max(p[0] for p in pairs)
    hi = min(p[1] for p in pairs)
    return [lo, hi] if lo <= hi else None


def conflicts(constraints):
    """All minimum-cardinality infeasible subsets, deterministic order."""
    for n in range(1, len(constraints) + 1):
        bad = []
        for group in itertools.combinations(constraints, n):
            if intersect(c["overhead_cycles"] for c in group) is None:
                bad.append([c["label"] for c in group])
        if bad:
            return bad
    return []


def schedule(width, latency):
    if width <= 0 or width % 2 or latency < 0:
        raise ValueError("positive even width and nonnegative latency required")
    q = width // 2
    duration = 2 * q + latency
    events = []
    for iteration in range(4):
        base = iteration * duration
        for tick in range(duration):
            phase = "row" if tick < q else "column" if tick < 2 * q else "drain"
            index = tick if phase == "row" else tick - q if phase == "column" else None
            launched = tick < 2 * q
            completed = tick - latency >= 0 and tick - latency < 2 * q
            events.append(
                {
                    "round": iteration + 1,
                    "cycle": base + tick,
                    "phase": phase,
                    "index": index,
                    "quadrants_parallel": 4,
                    "launch": launched,
                    "completion_boundary": base + tick + 1 if completed else None,
                    "completed_launch_cycle": base + tick - latency
                    if completed
                    else None,
                }
            )
    return {"round_cycles": duration, "kernel_cycles": 4 * duration, "events": events}


def constraint(label, interval, kernel):
    total = integer_cycles(interval)
    return {
        "label": label,
        "us_interval": interval,
        "total_cycles": total,
        "overhead_cycles": [max(0, total[0] - kernel), total[1] - kernel],
    }


def evaluate():
    models = []
    for offset in (0, -1):
        rows = []
        all_constraints = []
        for w, cy, fy in zip(WIDTHS, CPU_Y, FPGA_Y):
            timing = schedule(w, w // 2 + offset)
            kernel = timing["kernel_cycles"]
            graph = constraint(f"graph-W{w}", graph_interval(fy), kernel)
            constraints = [graph]
            text = None
            if w in TEXT:
                text = constraint(
                    f"text-W{w}", [TEXT[w] - 0.05, TEXT[w] + 0.05], kernel
                )
                constraints.append(text)
            all_constraints.extend(constraints)
            cpu = decode(cy)
            fpga = decode(fy)
            ci, fi = graph_interval(cy), graph_interval(fy)
            ratio = cpu / fpga
            ri = [ci[0] / fi[1], ci[1] / fi[0]]
            rows.append(
                {
                    "width": w,
                    "line_latency": w // 2 + offset,
                    "kernel_cycles": kernel,
                    "kernel_us": kernel * CLOCK_US,
                    "graph_cpu_us": cpu,
                    "graph_fpga_us": fpga,
                    "kernel_minus_graph_us": kernel * CLOCK_US - fpga,
                    "text_fpga_us": TEXT.get(w),
                    "kernel_minus_text_us": kernel * CLOCK_US - TEXT[w]
                    if w in TEXT
                    else None,
                    "graph": graph,
                    "text": text,
                    "joint_overhead_cycles": intersect(
                        c["overhead_cycles"] for c in constraints
                    ),
                    "graph_speedup": ratio,
                    "graph_speedup_interval": ri,
                    "text_speedup": SPEED.get(w),
                    "speedup_minus_text": ratio - SPEED[w] if w in SPEED else None,
                    "speedup_text_compatible": intersect(
                        [ri, [SPEED[w] - 0.5, SPEED[w] + 0.5]]
                    )
                    is not None
                    if w in SPEED
                    else None,
                    "schedule": timing,
                }
            )
        scope = {}
        for name, selected in (
            ("graph", [c for c in all_constraints if c["label"].startswith("graph")]),
            ("text", [c for c in all_constraints if c["label"].startswith("text")]),
            ("combined", all_constraints),
        ):
            scope[name] = {
                "common_nonnegative_overhead_cycles": intersect(
                    c["overhead_cycles"] for c in selected
                ),
                "minimum_conflicts": conflicts(selected),
            }
        models.append(
            {
                "candidate": "Qw" if offset == 0 else "Qw-1",
                "rows": rows,
                "compatibility": scope,
            }
        )
    return {
        "paper": "arXiv:2411.12401v1",
        "scope": "fixed launch/drain clock hypotheses; kernel is not total latency",
        "clock_mhz": 250,
        "rounds": 4,
        "figure_tolerance_y": 2,
        "text_tolerance_us": 0.05,
        "models": models,
    }


def write(output):
    data = evaluate()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    keys = [
        "candidate",
        "width",
        "line_latency",
        "kernel_cycles",
        "kernel_us",
        "graph_cpu_us",
        "graph_fpga_us",
        "kernel_minus_graph_us",
        "text_fpga_us",
        "kernel_minus_text_us",
        "graph_total_cycles",
        "graph_overhead_cycles",
        "text_total_cycles",
        "text_overhead_cycles",
        "joint_overhead_cycles",
        "graph_speedup",
        "graph_speedup_interval",
        "text_speedup",
        "speedup_minus_text",
        "speedup_text_compatible",
    ]
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        for model in data["models"]:
            for row in model["rows"]:
                record = {k: row.get(k) for k in keys}
                record["candidate"] = model["candidate"]
                for kind in ("graph", "text"):
                    for unit in ("total_cycles", "overhead_cycles"):
                        record[kind + "_" + unit] = (
                            row[kind][unit] if row[kind] else None
                        )
                for k, value in record.items():
                    if isinstance(value, list):
                        record[k] = json.dumps(value, separators=(",", ":"))
                writer.writerow(record)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    write(args.output)
