"""Published Yan D.4 arithmetic and explicitly local serial frame timing."""
import argparse
import csv
import json
from fractions import Fraction as F
from pathlib import Path

SOURCE = "https://raw.githubusercontent.com/mlresearch/v306/main/assets/yan26g/yan26g.pdf#page=27"
# name, LUT, FF, DSP, BRAM, full-layer latency lower/upper, II
LAYERS = [
    ("ResBlock", 286406, 205355, 128, 0, 106, 110, 1),
    ("Conv2D-1", 272507, 185414, 128, 0, 105, 107, 1),
    ("Conv2D-2", 550879, 383449, 256, 0, 105, 109, 1),
    ("Conv2D-3", 1123717, 839443, 256, 0, 116, 121, 1),
    ("Conv1D-1", 443451, 227267, 0, 0, 739, 741, 1),
    ("Conv1D-2", 451141, 242764, 0, 0, 739, 742, 1),
    ("Embedding", 1126, 297, 0, 64, 724, 724, 1),
    ("Readout", 582310, 312644, 640, 0, 90, 90, None),
]
TOTALS = (3711537, 2396633, 1408, 64)
STAGES = (("encoder", 193, "0.55"), ("temporal", 28, "0.08"),
          ("readout", 46, "0.14"))
TIMES = STAGES + (("incremental_total", 267, "0.77"),
                  ("body_4_3", 271, "0.77"))


def frequency_interval(cycles, printed_us):
    """Closed conservative rounding interval in MHz; no floating point."""
    t, half = F(printed_us), F(1, 200)
    if cycles <= 0 or t <= half:
        raise ValueError("positive cycles and time lower bound required")
    return F(cycles) / (t + half), F(cycles) / (t - half)


def frequency_analysis(rows):
    bounds = [(name, *frequency_interval(n, t)) for name, n, t in rows]
    low = max(x[1] for x in bounds)
    high = min(x[2] for x in bounds)
    return {
        "intervals_MHz": [
            {"name": name, "lower_exact": str(a), "upper_exact": str(b),
             "lower": float(a), "upper": float(b)}
            for name, a, b in bounds],
        "intersection_lower_exact": str(low),
        "intersection_upper_exact": str(high),
        "nonempty": low <= high,
        "lower_binding": [name for name, a, _ in bounds if a == low],
        "upper_binding": [name for name, _, b in bounds if b == high],
        "endpoint_rule": "closed conservative half printed unit",
    }


def simulate_frames(count=8):
    """Local serial service trace; published incremental latency is fixed."""
    if count < 1:
        raise ValueError("frames must be positive")
    trace = []
    cursor = 0
    for frame in range(count):
        start = cursor
        segments = []
        for name, cycles, _ in STAGES:
            end = cursor + cycles
            segments.append({"module": name, "start_cc": cursor, "end_cc": end,
                             "latency_cc": cycles,
                             "start_us": float(F(cursor, 350)),
                             "end_us": float(F(end, 350))})
            cursor = end
        trace.append({"frame": frame, "start_cc": start, "end_cc": cursor,
                      "latency_cc": cursor - start, "stages": segments})
    return {"identity": "local_serial_timing_only_not_HLS_or_numeric_inference",
            "clock_MHz": 350, "frames": trace, "total_cc": cursor,
            "total_us": float(F(cursor, 350)),
            "cross_frame_pipeline_or_cold_start_modelled": False}


def compute(frames=8):
    comparisons = []

    def compare(name, original, computed, tolerance, unit, relation="equal"):
        original, computed, tolerance = map(F, (original, computed, tolerance))
        ok = computed < original if relation == "less_than" else abs(computed-original) <= tolerance
        comparisons.append({"name": name, "unit": unit,
                            "original": float(original), "computed": float(computed),
                            "difference": float(computed-original),
                            "difference_exact": str(computed-original),
                            "tolerance": float(tolerance), "relation": relation,
                            "within_tolerance": ok})

    for i, key in enumerate(("LUT", "FF", "DSP", "BRAM")):
        compare("table14_sum_" + key, TOTALS[i], sum(row[i+1] for row in LAYERS), 0, "count")
    for key, used, available, printed in (
        ("LUT", TOTALS[0], 8460000, "43.9"),
        ("FF", TOTALS[1], 16920000, "14.2"),
        ("DSP58", TOTALS[2], 6864, "20.5"),
    ):
        compare("table15_" + key, printed, F(100*used, available), "0.05", "percent")
    bram_mb = F(TOTALS[3]*18, 1000)
    compare("table15_BRAM_capacity", "1.15", bram_mb, "0.005", "Mb")
    compare("table15_BRAM_utilization_bound", 1, 100*bram_mb/239, 0,
            "percent", "less_than")
    compare("table16_cycle_sum", 267, sum(x[1] for x in STAGES), 0, "CC")
    compare("body_minus_table16", 271, sum(x[1] for x in STAGES), 0, "CC")
    for name, n, t in TIMES:
        compare("time_" + name, t, F(n, 350), "0.005", "us")
    return {
        "identity": "published_table_recalculation_plus_local_timing",
        "source": SOURCE, "clock_MHz": 350,
        "conditions": {"distance": 9, "network": "TCN Large", "quantization": "W4A4 QAT",
                       "global_unstructured_magnitude_pruning": "80%",
                       "tool": "Vitis HLS 2025.2", "device": "VP1902"},
        "table14_columns": ["layer", "LUT", "FF", "DSP", "BRAM",
                            "full_latency_min_cc", "full_latency_max_cc", "II"],
        "table14_layers": LAYERS,
        "table14_printed_totals": TOTALS,
        "comparisons": comparisons,
        "frequency_table16": frequency_analysis(TIMES[:-1]),
        "frequency_all_including_body": frequency_analysis(TIMES),
        "simulation": simulate_frames(frames),
        "limitations": [
            "No author HLS source, synthesis, trained model or cache configuration.",
            "Full-layer ranges and II are transcribed, not summed into incremental latency.",
            "64 BRAM blocks interpreted as 18 decimal Kb each.",
            "Serial frames are a local scheduling assumption, not published throughput.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--frames", type=int, default=8)
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames must be positive")
    result = compute(args.frames)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with args.output.with_name("comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result["comparisons"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparisons"])
    print(json.dumps({"rows": len(result["comparisons"]),
                      "outside_tolerance": [r["name"] for r in result["comparisons"]
                                            if not r["within_tolerance"]],
                      "common_frequency": result["frequency_all_including_body"]["nonempty"],
                      "simulation_total_cc": result["simulation"]["total_cc"]}))
    # Successful arithmetic execution does not claim the printed tables agree.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
