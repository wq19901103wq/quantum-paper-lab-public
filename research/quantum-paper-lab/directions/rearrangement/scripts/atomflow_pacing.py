"""Replay AtomFlow Fig. 8 from predicted packet stamps and fixed FIFO models."""

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKETS = ROOT / "results/atomflow-packets-20261217/comparison.csv"
INPUT = ROOT / "results/atomflow-timeline-20261215/inputs.json"
T0, DELTA = 4.222, 0.7745
T0_RADIUS, DELTA_RADIUS = 0.0005, 0.00005
MODELS = {"slow": (800.0, 0.054), "fast": (120.0, 0.55)}


def load():
    with PACKETS.open(newline="", encoding="utf-8") as f:
        packet_rows = list(csv.DictReader(f))
    source = json.loads(INPUT.read_text(encoding="utf-8"))
    moves = source["moves"]
    if len(packet_rows) != 22 or len(moves) != 22:
        raise ValueError("Expected 22 packet predictions and 22 chart actions")
    for index, (row, move) in enumerate(zip(packet_rows, moves), start=1):
        if int(row["move"]) != index:
            raise ValueError("Packet rows must be ordered by move number")
        if abs(float(row["stamp"]) - round(float(row["stamp"]))) > 1e-9:
            raise ValueError("Packet stamps must be integral")
        if float(row["shown_ms"]) != move[0] or int(row["discard"]) != move[2]:
            raise ValueError("Notebook and timeline moves disagree")
    stamps = [int(r["stamp"]) for r in packet_rows]
    if stamps[0] != 2 or any(a >= b for a,b in zip(stamps, stamps[1:])):
        raise ValueError("Packet stamps must increase from anchor 2")
    chart = source["chart"]
    ticks = chart["ticks"]
    if len(ticks) != 8:
        raise ValueError("Expected eight chart ticks")
    scale = (ticks[-1] - ticks[0]) / 35
    if any(abs(px - ticks[0] - 5 * i * scale) > 1 for i, px in enumerate(ticks)):
        raise ValueError("Chart tick calibration mismatch")
    return packet_rows, moves, chart, scale


def replay(arrivals, distances, overhead, speed):
    starts, finishes = [], []
    finish = -math.inf
    for arrival, distance in zip(arrivals, distances):
        start = max(arrival, finish)
        finish = start + (overhead + distance / speed) / 1000
        starts.append(start)
        finishes.append(finish)
    return starts, finishes


def evaluate(packet_rows, moves, chart, scale, t0, delta, tag, explicit_arrivals=None):
    stamps = [int(r["stamp"]) for r in packet_rows]
    arrivals = explicit_arrivals if explicit_arrivals is not None else [
        t0 + (stamp - 2) * delta for stamp in stamps]
    distances = [move[1] for move in moves]
    output = []
    series = {"generation": ([(None, t) for t in arrivals], chart["generation"])}
    for name, (overhead, speed) in MODELS.items():
        starts, finishes = replay(arrivals, distances, overhead, speed)
        series[name] = (list(zip(starts, finishes)), chart[name])
    for name, (bounds, bars) in series.items():
        if len(bounds) != 22 or len(bars) != 22:
            raise ValueError("Chart series length mismatch")
        for i, ((start, end), (left, right, discard)) in enumerate(zip(bounds, bars)):
            if discard != moves[i][2]:
                raise ValueError(f"Discard color mismatch at move {i + 1}")
            for edge, px, predicted in (("start", left, start), ("end", right, end)):
                anchor = name == "generation" and i == 0 and edge == "end"
                if predicted is None:
                    # Each generation bar contributes only its end time.
                    continue
                figure_ms = (px - chart["ticks"][0]) / scale
                delta_ms = predicted - figure_ms
                delta_px = delta_ms * scale
                output.append({"condition": tag, "series": name, "move": i + 1,
                               "edge": edge, "anchor": int(anchor), "pixel": px,
                               "figure_ms": figure_ms, "predicted_ms": predicted,
                               "delta_ms": delta_ms, "delta_px": delta_px,
                               "within_1px": int(abs(delta_px) <= 1)})
    return output


def summarize(rows, scale):
    groups = {}
    for name in ("generation", "slow", "fast"):
        selected = [r for r in rows if r["series"] == name]
        scored = [r for r in selected if not r["anchor"]]
        outside = next((r for r in scored if not r["within_1px"]), None)
        groups[name] = {
            "recorded_boundaries": len(selected),
            "anchor_boundaries_excluded": sum(r["anchor"] for r in selected),
            "scored_boundaries": len(scored),
            "within_1px": sum(r["within_1px"] for r in scored),
            "max_abs_delta_px": max(abs(r["delta_px"]) for r in scored),
            "mean_signed_delta_ms": sum(r["delta_ms"] for r in scored) / len(scored),
            "first_outside_1px": None if outside is None else {
                "move": outside["move"], "edge": outside["edge"],
                "delta_px": outside["delta_px"]},
        }
    return groups


def uncertainty(packet_rows, moves, chart, scale):
    corners = [(T0 - T0_RADIUS, DELTA - DELTA_RADIUS),
               (T0 - T0_RADIUS, DELTA + DELTA_RADIUS),
               (T0 + T0_RADIUS, DELTA - DELTA_RADIUS),
               (T0 + T0_RADIUS, DELTA + DELTA_RADIUS)]
    corner_rows = [evaluate(packet_rows, moves, chart, scale, a, b, "corner") for a, b in corners]
    primary = corner_rows[0]
    results = []
    # The same identity/edge occurs in each corner; monotonic FIFO makes these extrema global.
    for i, base in enumerate(primary):
        if base["anchor"]:
            continue
        vals = [rows[i]["predicted_ms"] for rows in corner_rows]
        lo, hi = min(vals), max(vals)
        fig = base["figure_ms"]
        tol = 1 / scale
        excludes = hi < fig - tol or lo > fig + tol
        if excludes:
            results.append({"series": base["series"], "move": base["move"], "edge": base["edge"],
                            "figure_ms": fig, "reachable_ms": [lo, hi],
                            "tolerance_ms": tol, "excludes_entire_parameter_box": True})
    return {"t0_range_ms": [T0-T0_RADIUS, T0+T0_RADIUS],
            "delta_range_ms": [DELTA-DELTA_RADIUS, DELTA+DELTA_RADIUS],
            "monotonicity": "Each arrival and FIFO start/finish is nondecreasing in t0 and Δ (stamps≥2); four corners bound every edge over the whole rectangle.",
            "all_boundaries_common_fit_possible": False if results else None,
            "excluding_boundaries": results,
            "first_excluding_boundary": results[0] if results else None,
            "excluding_boundaries_count": len(results)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    packet_rows, moves, chart, scale = load()
    primary = evaluate(packet_rows, moves, chart, scale, T0, DELTA, "predicted_fixed_interval")
    actual = evaluate(packet_rows, moves, chart, scale, 0, 0, "actual_arrival_baseline",
                      [float(row["shown_ms"]) for row in packet_rows])
    groups = summarize(primary, scale)
    actual_groups = summarize(actual, scale)
    raw_packet = PACKETS.read_bytes()
    metrics = {
        "paper_reproduced": False,
        "scope": "Fig. 8 packet-stamp predicted arrivals through original FIFO execution equations (1)-(3)",
        "source": {"paper": "AtomFlow arXiv:2607.11490v1, pp. 7-8, Fig. 8, Eqs. (1)-(3)",
                  "packet_csv_sha256": hashlib.sha256(raw_packet).hexdigest(),
                  "timeline_inputs_sha256": hashlib.sha256(INPUT.read_bytes()).hexdigest()},
        "parameters": {"t0_ms": T0, "delta_ms": DELTA, "first_stamp_anchor": 2,
                        "slow_transfer_us": 800.0, "slow_speed_um_per_us": 0.054,
                        "fast_transfer_us": 120.0, "fast_speed_um_per_us": 0.55,
                        "distance_um": sum(m[1] for m in moves), "pixels_per_ms": scale,
                        "tolerance_px": 1},
        "main": {"boundary_records": len(primary), "groups": groups,
                 "all_scored_boundaries_within_1px": all(
                     g["within_1px"] == g["scored_boundaries"] for g in groups.values())},
        "actual_arrival_baseline": {"description": "Original notebook packet shown_ms values; separate baseline, not fitted.",
                                    "groups": actual_groups},
        "rounding_uncertainty_diagnostic": uncertainty(packet_rows, moves, chart, scale),
        "limitations": ["Single example trajectory; not a repeated hardware timing study.",
                        "Chart coordinates are pixel-derived and quantized.",
                        "Ideal FIFO excludes unmodeled controller and transport effects."],
    }
    output = []
    for r in primary + actual:
        output.append({k: round(v, 9) if isinstance(v, float) else v for k, v in r.items()})
    stream = io.StringIO(newline="")
    fields = ["condition", "series", "move", "edge", "anchor", "pixel", "figure_ms",
              "predicted_ms", "delta_ms", "delta_px", "within_1px"]
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(output)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    args.output.with_name("comparison.csv").write_text(stream.getvalue(), encoding="utf-8")


if __name__ == "__main__":
    main()
