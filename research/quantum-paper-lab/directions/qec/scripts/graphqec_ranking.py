"""Rank and exact-test GraphQEC Table 1 color-code baselines; stdlib only."""

import argparse
import csv
import json
import math
from pathlib import Path

QEC = Path(__file__).resolve().parents[1]
D = (3, 5, 7, 9, 11)


def s11(e, n, r):
    q = e / n
    return -math.expm1(math.log1p(-2 * q) / r) / 2


def binom_two_sided(n, k):
    k = min(k, n - k)
    if not n:
        return 1.0
    lp = (
        math.lgamma(n + 1)
        - math.lgamma(k + 1)
        - math.lgamma(n - k + 1)
        - n * math.log(2)
    )
    term = math.exp(lp)
    total = term
    for i in range(k, 0, -1):
        term *= i / (n - i + 1)
        total += term
    return min(1.0, 2 * total)


def paired_bounds(n, a, b):
    # For fixed marginal difference, exact two-sided p is monotone in discordant total.
    overlaps = (max(0, a + b - n), min(a, b))
    vals = []
    for overlap in set(overlaps):
        x, y = a - overlap, b - overlap
        vals.append(binom_two_sided(x + y, min(x, y)))
    return min(vals), max(vals)


def fisher_two_sided(n, a, b):
    total = a + b
    lo = max(0, total - n)
    hi = min(n, total)
    mode = min(hi, max(lo, ((total + 1) * (n + 1)) // (2 * n + 2)))
    logs = [0.0] * (hi - lo + 1)
    logs[mode - lo] = (
        math.lgamma(n + 1)
        - math.lgamma(mode + 1)
        - math.lgamma(n - mode + 1)
        + math.lgamma(n + 1)
        - math.lgamma(total - mode + 1)
        - math.lgamma(n - total + mode + 1)
    )
    for x in range(mode, hi):
        logs[x + 1 - lo] = (
            logs[x - lo]
            + math.log(n - x)
            - math.log(x + 1)
            + math.log(total - x)
            - math.log(n - total + x + 1)
        )
    for x in range(mode, lo, -1):
        logs[x - 1 - lo] = (
            logs[x - lo]
            + math.log(x)
            - math.log(n - x + 1)
            + math.log(n - total + x)
            - math.log(total - x + 1)
        )
    peak = max(logs)
    ps = [math.exp(v - peak) for v in logs]
    z = sum(ps)
    cdf = sum(ps[: a - lo + 1]) / z
    sf = sum(ps[a - lo :]) / z
    return min(1.0, 2 * min(cdf, sf))


def calculate():
    with (QEC / "references/graphqec-table1.csv").open(
        encoding="utf-8", newline=""
    ) as f:
        paper = list(csv.DictReader(f))
    archived = json.loads(
        (QEC / "results/graphqec-table-joint-20261218/metrics.json").read_text()
    )
    local = {
        (int(x["code"][3:]), x["decoder"]): x
        for x in archived["records"]
        if x["code"].startswith("TCd") and x["decoder"] in ("BPOSD", "ConcatMatching")
    }
    rows = []
    for d in D:
        for method in ("BPOSD", "ConcatMatching"):
            raw = next(
                x
                for x in paper
                if int(x["rmax"]) + 1 == d
                and int(x["k"]) == 1
                and x["decoder"] == method
            )
            l = local[d, method]
            n0, e0 = int(raw["shots"]), int(raw["errors"])
            n1, e1 = l["shots_local"], l["local_wrong_bits"]
            rows.append(
                dict(
                    paper_delta_vs_print=s11(e0, n0, d) - float(raw["mean"]),
                    d=d,
                    method=method,
                    paper_line=int(raw["line"]),
                    paper_shots=n0,
                    paper_errors=e0,
                    paper_printed=float(raw["mean"]),
                    paper_printed_std=float(raw["std"]),
                    paper_tolerance=float(raw["tolerance"]),
                    paper_s11=s11(e0, n0, d),
                    local_shots=n1,
                    local_errors=e1,
                    local_s11=s11(e1, n1, d),
                    local_delta_vs_paper_count=s11(e1, n1, d) - s11(e0, n0, d),
                    local_delta_vs_paper_print=s11(e1, n1, d) - float(raw["mean"]),
                    local_input="results/graphqec-table-joint-20261218/metrics.json; underlying archived color-code counts",
                )
            )
    for version, nkey, ekey in [
        ("paper", "paper_shots", "paper_errors"),
        ("local", "local_shots", "local_errors"),
    ]:
        for d in D:
            a = next(x for x in rows if x["d"] == d and x["method"] == "BPOSD")
            b = next(x for x in rows if x["d"] == d and x["method"] == "ConcatMatching")
            n1, n2 = a[nkey], b[nkey]
            if n1 == n2:
                lo, hi = paired_bounds(n1, a[ekey], b[ekey])
                fisher = fisher_two_sided(n1, a[ekey], b[ekey])
                unequal = False
            else:
                lo = hi = fisher = None
                unequal = True
            direction = (
                "BPOSD_worse"
                if a[ekey] * n2 > b[ekey] * n1
                else "ConcatMatching_worse"
                if a[ekey] * n2 < b[ekey] * n1
                else "tie"
            )
            a[version + "_ranking"] = {
                "bposd_minus_concat_errors": None if unequal else a[ekey] - b[ekey],
                "s11_delta": s11(a[ekey], n1, d) - s11(b[ekey], n2, d),
                "log2_min_p": None if unequal else min(0, 1 - abs(a[ekey] - b[ekey])),
                "direction": direction,
                "same_n": not unequal,
                "unknown_pair_exact_mcnemar_p_range": [lo, hi],
                "unpaired_fisher_two_sided": fisher,
                "unequal_denominators_separate": unequal,
            }
        for d in D:
            a = next(x for x in rows if x["d"] == d and x["method"] == "BPOSD")
            bounds = a[version + "_ranking"]["unknown_pair_exact_mcnemar_p_range"]
            a[version + "_ranking"]["bonferroni_p_range"] = (
                None if bounds[0] is None else [min(1, x * 5) for x in bounds]
            )
            fisher = a[version + "_ranking"]["unpaired_fisher_two_sided"]
            a[version + "_ranking"]["bonferroni_fisher"] = (
                None if fisher is None else min(1, fisher * 5)
            )
    return {
        "source": "Hu et al. arXiv:2502.19971v2 Table 1, color-code simulation rows, p=0.005; initial_submission raw-count extract in references/graphqec-table1.csv",
        "metric": "S11 logical error per logical bit per cycle; k=1, r=d",
        "pairing": "No paired outcome vectors are present in the local input records; feasible overlaps are bounded by the fixed margins. Equal-shot McNemar and unpaired conditional Fisher exact tests are listed; Bonferroni controls five distance comparisons.",
        "records": rows,
    }


def write(data, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    fields = [
        "d",
        "method",
        "paper_line",
        "paper_shots",
        "paper_errors",
        "paper_printed",
        "paper_printed_std",
        "paper_tolerance",
        "paper_s11",
        "paper_delta_vs_print",
        "local_shots",
        "local_errors",
        "local_s11",
        "local_delta_vs_paper_count",
        "local_delta_vs_paper_print",
        "local_input",
        "paper_ranking",
        "local_ranking",
    ]
    with path.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in data["records"]:
            w.writerow(
                {
                    **r,
                    "paper_ranking": json.dumps(
                        r.get("paper_ranking"), separators=(",", ":")
                    ),
                    "local_ranking": json.dumps(
                        r.get("local_ranking"), separators=(",", ":")
                    ),
                }
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    a = p.parse_args()
    write(calculate(), a.output)
