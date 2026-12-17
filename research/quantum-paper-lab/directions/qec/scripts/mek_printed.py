"""Exhaustive ten-resource comparison of printed Fig. 8b circuit 3 and Fig. 4."""
import argparse
import csv
import json
import math
from pathlib import Path
from mek_postselection import PAPER as ORIGINAL, TOL, run_block

RAW_PAPER = dict(ORIGINAL, second=ORIGINAL['first'])
# Convert ordinary powers of p to sums over the 10 independent error positions.
PAPER = {
    key: [sum(a * math.comb(10-j, w-j) for j, a in enumerate(poly) if j <= w)
          for w in range(11)]
    for key, poly in RAW_PAPER.items()
}


def enumerate_weights(circuit):
    label = {"fig4": "fig4", "printed_b3": "b3"}[circuit]
    sums = [dict.fromkeys(PAPER, 0.0) for _ in range(11)]
    faults = {key: [] for key in ("first", "second", "either")}
    for mask in range(1 << 10):
        w = mask.bit_count()
        values, _ = run_block(label, mask)
        for key in PAPER:
            sums[w][key] += values[key]
        if w == 1:
            for key in faults:
                if values[key] > TOL:
                    faults[key].append(mask)
    return sums, faults


def evaluate(coeff, p):
    return sum(c * p**w * (1-p)**(10-w) for w, c in enumerate(coeff))


def build():
    ref, _ = enumerate_weights("fig4")
    printed, faults = enumerate_weights("printed_b3")
    rows = []
    for w in range(11):
        for metric in ("accept", "first", "second", "either"):
            paper = PAPER[metric][w]
            value = printed[w][metric]
            rows.append({
                "weight": w, "metric": metric, "paper_coefficient": paper,
                "printed_b3_coefficient": value, "difference": value-paper,
                "fig4_coefficient": ref[w][metric],
                "printed_minus_fig4": value-ref[w][metric],
            })
    points = []
    for p in (0, 0.001, 0.01, 0.05):
        for metric in PAPER:
            paper = evaluate(PAPER[metric], p)
            value = evaluate([r[metric] for r in printed], p)
            baseline = evaluate([r[metric] for r in ref], p)
            points.append({"p": p, "metric": metric, "paper": paper,
                           "printed_b3": value, "difference": value-paper,
                           "fig4": baseline, "printed_minus_fig4": value-baseline})
    return {
        "source": "https://arxiv.org/pdf/1204.4221v1",
        "tolerance": TOL, "enumerated_patterns": 1024,
        "circuit": "literal printed Fig. 8b third circuit embedded in Fig. 4",
        "weight_coefficients": {k: [r[k] for r in printed] for k in PAPER},
        "fig4_weight_coefficients": {k: [r[k] for r in ref] for k in PAPER},
        "paper_coefficients": PAPER, "single_fault_masks_breaking_quadratic_suppression": faults,
        "output_symmetry_max_coefficient_difference": max(
            abs(a["first"]-a["second"]) for a in printed),
        "paper_max_abs_coefficient_difference": max(
            abs(printed[w][k]-PAPER[k][w]) for w in range(11) for k in PAPER),
        "fixed_p_points": points, "comparison_rows": rows,
        "comparison_file": "comparison.csv",
        "limitation": "diagnostic simulation; does not establish that the paper generated its Sec. III results with printed circuit b3",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = build()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    p_summary = []
    for p in (0, 0.001, 0.01, 0.05):
        group = {r["metric"]: r for r in result["fixed_p_points"] if r["p"] == p}
        accept = group["accept"]
        row = {"p": p, "paper_accept": accept["paper"],
               "printed_accept": accept["printed_b3"],
               "accept_difference": accept["difference"]}
        for metric in ("first", "second", "either"):
            point = group[metric]
            paper_rate = point["paper"] / accept["paper"]
            printed_rate = point["printed_b3"] / accept["printed_b3"]
            row[metric+"_paper_conditional"] = paper_rate
            row[metric+"_printed_conditional"] = printed_rate
            row[metric+"_conditional_difference"] = printed_rate-paper_rate
        p_summary.append(row)
    summary = {
        "source": result["source"], "tolerance": TOL, "enumerated_patterns": 1024,
        "circuit": result["circuit"],
        "single_fault_masks_breaking_quadratic_suppression":
            result["single_fault_masks_breaking_quadratic_suppression"],
        "output_symmetry_max_coefficient_difference":
            result["output_symmetry_max_coefficient_difference"],
        "paper_max_abs_coefficient_difference":
            result["paper_max_abs_coefficient_difference"],
        "fixed_p_conditioned_comparison": p_summary,
        "comparison_file": "comparison.csv", "limitation": result["limitation"],
    }
    args.output.write_text(json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        fields = ["weight","metric","paper_coefficient","printed_b3_coefficient","difference","fig4_coefficient","printed_minus_fig4"]
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["comparison_rows"])


if __name__ == "__main__":
    main()
