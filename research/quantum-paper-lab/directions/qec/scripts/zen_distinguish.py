"""Quantify Fig. 9b curve separation at the paper's finite per-point budget."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import NormalDist
from itertools import combinations

import zen_fault_orders as faults

ROOT = Path(__file__).resolve().parents[1]
ORDERS = ROOT / "results/zen-orders-20261217/metrics.json"
GRID = ROOT / "results/zen-grid-20261215/metrics.json"
FIG = GRID.with_name("comparison.csv")
N_SHOTS = 10_000_000
Z_4 = 4.0
Z_FAMILY = NormalDist().inv_cdf(1 - .05/(2*20))
Z_ALL = NormalDist().inv_cdf(1 - .05/(2*20*14))


def evaluate(accepted, failed, p):
    return faults.point_analysis(p, len(accepted)-1, {
        "accepted_k": accepted, "accepted_failed_k": failed,
        "total_labels": accepted[0]
    })


def sigma(q, acceptance):
    return math.sqrt(q * (1.0 - q) / (N_SHOTS * acceptance))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    orders = json.loads(ORDERS.read_text())
    grid = json.loads(GRID.read_text())
    pvals = [r["p"] for r in orders["results"][0]["samples"]]
    curves = {}
    for row in orders["results"]:
        curves[row["id"]] = [evaluate(row["accepted"], row["failed"], p) for p in pvals]
    # Curve 0 already represents the published flag circuit.
    printed = orders["results"][0]
    flag = grid["flag"]["counts"]
    if (printed["id"] != 0 or any(printed[k] != flag[k] for k in ("accepted", "failed"))
            or len(curves) != 15 or len(pvals) != 20):
        raise ValueError("unexpected candidate set or printed circuit")
    for key in ("flag", "msmt"):
        counts = grid[key]["counts"]
        if counts["denominator"] != counts["accepted"][0]:
            raise ValueError("invalid zero-fault acceptance")
    counts = grid["msmt"]["counts"]
    curves["msmt"] = [evaluate(counts["accepted"], counts["failed"], p) for p in pvals]
    panels = {"flag": [], "msmt": []}
    with FIG.open(newline="") as handle:
        for row in csv.DictReader(handle):
            if row["circuit"] in panels:
                panels[row["circuit"]].append(row)
    for panel, readings in panels.items():
        if [float(r["p"]) for r in readings] != pvals:
            raise ValueError("noise grid mismatch")
        for r, item in zip(readings, curves[0 if panel=="flag" else "msmt"]):
            if not math.isclose(float(r["exact"]), item["exact"], rel_tol=1e-12):
                raise ValueError("published circuit evaluation changed")

    rows, hits, pairs = [], {}, []
    for name, samples in curves.items():
        hits[name] = 0
        panel = "msmt" if name == "msmt" else "flag"
        for i, sample in enumerate(samples):
            q, a = sample["exact"], sample["acceptance"]
            paper = float(panels[panel][i]["paper"])
            low, high, se = faults.tolerance_band(q, a)
            hits[name] += int(low <= paper <= high)
            rows.append(dict(curve=name, index=i, p=pvals[i], paper=paper, q=q,
                             delta=q-paper, relative_delta=q/paper-1, acceptance=a,
                             effective_shots=N_SHOTS*a, binomial_sigma=se,
                             figure_tolerance_low=low, figure_tolerance_high=high,
                             within_original_tolerance=low <= paper <= high))
    if any(hits[r["id"]] != r["hits"] for r in orders["results"]):
        raise ValueError("changed figure tolerance")
    for left, right in combinations(curves, 2):
        z, delta = [], []
        for a, b in zip(curves[left], curves[right]):
            q, r = a["exact"], b["exact"]
            se = math.hypot(sigma(q, a["acceptance"]), sigma(r, b["acceptance"]))
            delta.append(r-q)
            z.append(abs(r-q)/se)
        peak = z.index(max(z))
        pairs.append(dict(left=left, right=right, max_z=z[peak], p_at_max=pvals[peak],
                          delta_at_max=delta[peak], z=z,
                          over_4sigma=sum(v >= Z_4 for v in z),
                          over_20=sum(v >= Z_FAMILY for v in z),
                          over_280=sum(v >= Z_ALL for v in z) if left==0 and right!="msmt" else None))
    out = dict(paper_reproduced=False, paper="arXiv:2402.17761, Fig. 9b",
               budget_per_point=N_SHOTS, p=pvals, sampling="independent, effective shots N*A",
               readout_tolerance_dex=.06, readout_sigma_multiplier=4, points_passed=hits,
               threshold_20=Z_FAMILY, threshold_280=Z_ALL,
               global_flag_pass=[r["id"] for r in orders["results"] if r["passes"]],
               source_files=[str(f.relative_to(ROOT)) for f in (ORDERS, GRID, FIG)],
               curve_count=len(curves), all_pairs=pairs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, allow_nan=False)+"\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
