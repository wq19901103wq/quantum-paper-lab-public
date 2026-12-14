"""Recount the three-model NV sensing benchmarks in arXiv:2607.25145v1."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


MODELS = {"gpt-5.4": "GPT-5.4", "gpt-5.5": "GPT-5.5", "gpt-5.6-sol": "GPT-5.6 Sol"}
EFFORTS = ("low", "medium", "high", "xhigh")
CHECKPOINTS = ("cp01", "cp02", "cp03", "cp04", "cp05")
CONDITIONS = {"context_0": "protocol_only", "context_A": "domain_facts", "context_B": "model_first"}
PREDICTIONS = {"resonance_present": "present", "resonance_absent": "absent"}


def rows(path):
    """Read the released UTF-8 tables without modifying the author checkout."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def ramsey_counts(benchmarks, three):
    """Pool manual labels, requiring all 20 distinct responses at every checkpoint."""
    passes = Counter()
    for slug, model in MODELS.items():
        path = three / "ramsey" / slug / "manual_calibration_residual_scores.csv"
        if slug == "gpt-5.5":
            path = benchmarks / "nv-checkpoint-review-2026-06/results/manual_calibration_residual_scores_2026-07-11.csv"
        seen = Counter()
        for row in rows(path):
            effort, cp = row["reasoning_effort"], row["checkpoint_id"]
            seen[effort, cp, int(row["replicate"])] += 1
            passes[model, effort, cp] += {"pass": 1, "fail": 0}[row["calibration_residual_score"]]
        expected = {(e, c, i): 1 for e in EFFORTS for c in CHECKPOINTS for i in range(1, 21)}
        if seen != expected:
            raise ValueError(f"Incomplete or duplicate Ramsey response in {path}")
    reference = {(r["model"], r["reasoning_effort"], r["checkpoint_id"]): int(r["passes"])
                 for r in rows(three / "ramsey/three_model_checkpoint_summary.csv")}
    if dict(passes) != reference:
        raise ValueError("Manual counts differ from the figure 3 input")
    return [{"model": m, "effort": e, "passes": sum(passes[m, e, c] for c in CHECKPOINTS),
             "total": 100, "passes_by_checkpoint": {c: passes[m, e, c] for c in CHECKPOINTS}}
            for m in MODELS.values() for e in EFFORTS]


def podmr_counts(original, three):
    """Reconstruct the confusion matrices from individual predictions and measurement labels."""
    labels = {r["case_id"]: r["resonance_label"] for r in rows(original / "labels/gold_labels.csv")}
    if Counter(labels.values()) != {"present": 24, "absent": 72}:
        raise ValueError("Unexpected measurement labels")
    grouped = defaultdict(Counter)
    expected = {(e, c, case, rep): 1 for e in EFFORTS for c in CONDITIONS
                for case in labels for rep in range(1, 4)}
    for slug, model in MODELS.items():
        files = [(None, three / "podmr" / slug / "joined_predictions.csv")]
        if slug == "gpt-5.5":
            files = [(e, original / "results" / f"{slug}-{e}" / folder / "joined_predictions.csv")
                     for e in EFFORTS for folder in ("context_0_protocol_only", "domain_facts_vs_model_first")]
        seen = Counter()
        for effort_from_path, path in files:
            for row in rows(path):
                effort = effort_from_path or row["reasoning_effort"]
                case, ctx = row["case_id"], row["context_id"]
                gold, predicted = labels[case], PREDICTIONS[row["prediction"]]
                if gold != row["gold_label"]:
                    raise ValueError(f"Conflicting label for {case} in {path}")
                outcome = ("T" if predicted == gold else "F") + ("P" if predicted == "present" else "N")
                seen[effort, ctx, case, int(row["replicate"])] += 1
                grouped[model, effort, CONDITIONS[ctx]][outcome] += 1
        if seen != expected:
            raise ValueError(f"Incomplete or duplicate pODMR decision for {model}")

    records = []
    for row in rows(three / "podmr/three_model_case_bootstrap.csv"):
        key = (row["model"], row["reasoning_effort"], row["condition"])
        counts = grouped.pop(key)
        if any(counts[k] != int(row[k.lower()]) for k in ("TP", "TN", "FP", "FN")):
            raise ValueError(f"Counts differ from the figure 4 input at {key}")
        records.append({"model": key[0], "effort": key[1], "condition": key[2],
                        **{k: counts[k] for k in ("TP", "TN", "FP", "FN")},
                        "accuracy": (counts["TP"] + counts["TN"]) / 288, "fpr": counts["FP"] / 216})
    if grouped:
        raise ValueError("Missing cells in figure 4 input")
    return records


def main():
    """Write the v1 Ramsey and pODMR point estimates to a file or standard output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", required=True, type=Path, help="author repository at commit 6457379")
    parser.add_argument("--output", type=Path, help="destination for the JSON counts")
    args = parser.parse_args()
    benchmarks = args.upstream / "benchmarks"
    three = benchmarks / "three-model-comparison-2026-07"
    original = benchmarks / "podmr-model-first-resonance-2026-05"
    ramsey = ramsey_counts(benchmarks, three)
    podmr = podmr_counts(original, three)
    report = json.dumps({"paper": "arXiv:2607.25145v1", "ramsey": ramsey, "podmr": podmr}, indent=2)
    if args.output:
        args.output.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
