"""Compare existing ED8a counts with explicitly approximate paper figure readings.

No sampling, fitting or changes to the original run. Paper reading ranges are
not statistical intervals; local intervals describe Monte Carlo variation only.
"""
import argparse
import hashlib
import json
from pathlib import Path


def compare(metrics, readings):
    """Keep endpoint levels and relative decreases; do not equate all curves to 17%."""
    ratios = {(r["distance"], r["rounds"]): r for r in metrics["ratios"]}
    result = []
    for paper in readings["series"]:
        distance = paper["distance"]
        endpoints = []
        for rounds in (4, 20):
            local = ratios[distance, rounds]
            low, high = paper["ratio_reading_ranges"][str(rounds)]
            endpoints.append({
                "rounds": rounds,
                "paper_reading_range": [low, high],
                "local_ratio": local["ratio"],
                "local_standard_error": local["standard_error"],
                "local_approx95": [local["ratio"] - 1.96 * local["standard_error"],
                                   local["ratio"] + 1.96 * local["standard_error"]],
                "local_relative_to_paper_reading_range":
                    [local["ratio"] / high - 1, local["ratio"] / low - 1],
            })
        p4, p20 = [e["paper_reading_range"] for e in endpoints]
        local20 = ratios[distance, 20]
        result.append({
            "distance": distance, "next_distance": distance + 2,
            "endpoints": endpoints,
            "paper_decrease_reading_range": [1 - p20[1] / p4[0], 1 - p20[0] / p4[1]],
            "local_decrease": -local20["change_from_four"],
            "local_decrease_approx95": [-v for v in reversed(local20["change_approx95"])],
        })
    return result


def plot(output, metrics, comparisons):
    """Plot absolute ratios, with distinct meanings for paper and local whiskers."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(11.5, 4.3), sharex=True, sharey=True)
    for ax, comparison in zip(axes, comparisons):
        d = comparison["distance"]
        rows = sorted((r for r in metrics["ratios"] if r["distance"] == d and r["rounds"] >= 4),
                      key=lambda r: r["rounds"])
        ax.errorbar([r["rounds"] for r in rows], [r["ratio"] for r in rows],
                    yerr=[1.96 * r["standard_error"] for r in rows],
                    fmt="o-", color="#2867A1", markersize=3, linewidth=1.1,
                    label="Local simulation (95%)")
        bounds = [e["paper_reading_range"] for e in comparison["endpoints"]]
        ax.errorbar([4, 20], [(lo + hi) / 2 for lo, hi in bounds],
                    yerr=[(hi - lo) / 2 for lo, hi in bounds], fmt="s",
                    color="#B55021", markersize=5, capsize=5,
                    label="Paper (read-off range)")
        ax.set(title=f"d = {d} / {d + 2}", xlabel="QEC rounds", xlim=(3, 21), ylim=(1.4, 2.2))
        ax.set_xticks([4, 8, 12, 16, 20])
        ax.grid(alpha=0.2)
    axes[0].set_ylabel("LEPR(d) / LEPR(d+2)")
    axes[1].legend(loc="lower left", fontsize=8)
    fig.suptitle("Extended Data Fig. 8a: paper endpoints vs existing simulation", fontsize=13)
    fig.text(0.5, 0.035, "Paper ranges describe image-reading precision, NOT confidence intervals.\n"
             "Local intervals are pointwise sampling intervals; circuit differences are not included.",
             ha="center", fontsize=9)
    fig.subplots_adjust(left=0.07, right=0.98, bottom=0.24, top=0.85, wspace=0.12)
    fig.savefig(output / "comparison.png", dpi=180)
    fig.savefig(output / "comparison.svg")
    plt.close(fig)


def main():
    """Read an existing run and paper readings, write a separate analysis directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--readings", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics = json.loads((args.results / "metrics.json").read_text())
    readings = json.loads(args.readings.read_text())
    comparisons = compare(metrics, readings)
    args.output.mkdir(parents=True, exist_ok=False)
    inputs = [args.results / "metrics.json", args.results / "records.jsonl",
              args.results / "run.json", args.readings, Path(__file__)]
    report = {
        "analysis": "ED8a_endpoint_comparison", "new_shots": 0,
        "parent_total_shots": metrics["total_shots"],
        "inputs_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        "paper_source": readings,
        "decrease_definition": "1 - ratio(20)/ratio(4); positive means worse suppression",
        "series": comparisons,
        "paper_reproduced": False,
        "conclusion": "d3/d5 disagrees in level and endpoint change; d5/d7 and d7/d9 are closer "
                      "at the available figure precision. No attribution to a specific circuit difference.",
        "limitations": ["Paper ranges are conservative image readings, not author data or confidence intervals.",
                        "Local intervals are pointwise; sharing the four-round reference correlates changes.",
                        "Original circuit, point values, sampling budget and versions remain unavailable."],
    }
    (args.output / "comparison.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    plot(args.output, metrics, comparisons)
    for row in comparisons:
        endpoints = row["endpoints"]
        print(f"d{row['distance']}/d{row['next_distance']}: "
              f"local {endpoints[0]['local_ratio']:.5f} -> {endpoints[1]['local_ratio']:.5f}; "
              f"decrease {100 * row['local_decrease']:.2f}%; "
              f"paper endpoint read-off {endpoints[0]['paper_reading_range']} -> "
              f"{endpoints[1]['paper_reading_range']}")


if __name__ == "__main__":
    main()
