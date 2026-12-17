#!/usr/bin/env python3
"""Integer-count and conditional Fisher diagnostics for archived Colmenarez Fig. 5/S4."""

from __future__ import annotations
import argparse
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
RUN = HERE / "results" / "colmenarez-s4-repeat-20261217"
SPLIT = HERE / "results" / "colmenarez-slice-20261215" / "full"
ALPHA_FAMILY = 0.05 / 362
REL_TOL = 1e-4
MAX_SUPPORT = 20000


def count_range(q: float, n: int, rel_tol: float = REL_TOL) -> tuple[int, int]:
    if q <= 0:
        return (0, 0)
    return (
        max(0, math.ceil(n * q * (1 - rel_tol) - 1e-12)),
        math.floor(n * q * (1 + rel_tol) + 1e-12),
    )


def _logchoose(n: int, k: int) -> float:
    if k < 0 or k > n:
        return -math.inf
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher_two_sided_bound(x: int, n1: int, y: int, n2: int) -> tuple[float, str]:
    """Fisher probability-order two-sided; p=1 is a valid upper bound for wide supports."""
    total = x + y
    low = max(0, n1 - (n1 + n2 - total))
    high = min(n1, total)
    if high - low + 1 > MAX_SUPPORT:
        return 1.0, "support_too_large_p_upper_bound_1"
    logs = [
        _logchoose(n1, k) + _logchoose(n2, total - k) - _logchoose(n1 + n2, total)
        for k in range(low, high + 1)
    ]
    observed = logs[x - low]
    peak = max(logs)
    den = math.fsum(math.exp(v - peak) for v in logs)
    num = math.fsum(math.exp(v - peak) for v in logs if v <= observed + 1e-6)
    return min(1.0, num / den), "fisher_probability_order_two_sided"


def key(r):
    return r["layout"], r["scheme"], int(r["d"]), int(r["index"])


def load_grid():
    with (RUN / "comparison.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    grid = {key(r): r for r in rows if r["sample"] == "grid"}
    if len(grid) != 362:
        raise ValueError(f"expected 362 unique grid rows, got {len(grid)}")
    return list(grid.values())


def scenarios(d, q, n, x, selected=False):
    for author_n in (10_000_000, 40_000_000):
        lo, hi = count_range(q, author_n)
        if lo > hi:
            raise ValueError("no compatible integer count")
        d[f"author_{author_n}_possible_errors"] = [lo, hi]
        name = f"fisher_{author_n}"
        # If even one possible count requires the trivial bound, it bounds the union.
        bound, method = fisher_two_sided_bound(x, n, hi, author_n)
        if bound < 1:
            bound = max(
                [bound]
                + [fisher_two_sided_bound(x, n, c, author_n)[0] for c in range(lo, hi)]
            )
        d[name + "_p_upper"] = bound
        d[name + "_method"] = method
        if not selected:
            d[name + "_family_significant"] = bound < ALPHA_FAMILY


def run():
    rows = load_grid()
    with (RUN / "comparison.csv").open(newline="") as f:
        archive = {(key(r), r["sample"]): r for r in csv.DictReader(f)}
    with (SPLIT / "comparison.csv").open(newline="") as f:
        split = {(key(r), r["sample"]): r for r in csv.DictReader(f)}
    details = []
    followups = []
    for r in rows:
        k = key(r)
        q = float(r["paper"])
        n, x = int(r["shots"]), int(r["errors"])
        orig = [split[k, l] for l in ("old", "new")]
        assert sum(int(v["errors"]) for v in orig) == x
        assert sum(int(v["shots"]) for v in orig) == n
        d = {
            "layout": k[0],
            "scheme": k[1],
            "d": k[2],
            "index": k[3],
            "paper_rate": q,
            "local_grid_shots": n,
            "local_grid_errors": x,
            "local_grid_rate": x / n,
            "rate_difference": x / n - q,
            "three_sigma_pass": r["within"] == "True",
            "journal_worst": float(r["journal_worst"]),
            "journal_three_sigma_pass": r["journal_within"] == "True",
        }
        scenarios(d, q, n, x)
        details.append(d)
        if (k, "fresh") not in archive:
            continue
        fresh, pooled = (archive[k, l] for l in ("fresh", "pooled"))
        assert all(
            int(r[field]) + int(fresh[field]) == int(pooled[field])
            for field in ("shots", "errors")
        )
        item = {
            field: d[field]
            for field in ("layout", "scheme", "d", "index", "paper_rate")
        }
        for v in (fresh, pooled):
            label = v["sample"]
            counts = {
                "shots": int(v["shots"]),
                "errors": int(v["errors"]),
                "rate": float(v["local"]),
                "delta": float(v["delta"]),
                "limit": float(v["limit"]),
                "within": v["within"] == "True",
            }
            scenarios(counts, q, counts["shots"], counts["errors"], selected=True)
            item[label] = counts
        followups.append(item)
        if k == ("rotated", "ME", 11, 5):
            target = dict(d)
            for i, v in enumerate(orig, 1):
                for field in ("shots", "errors"):
                    target[f"original_batch_{i}_{field}"] = int(v[field])
            for label, v in (("followup", fresh), ("pooled", pooled)):
                for field in ("shots", "errors"):
                    target[f"{label}_{field}"] = int(v[field])
            target["pooled_rate"] = float(pooled["local"])
    assert len(followups) == 4
    return {
        "paper_id": "arxiv:2601.05113",
        "scope": "362个图5加态/S4可读点；诊断不计作整篇达标",
        "sources": [
            "results/colmenarez-s4-repeat-20261217/comparison.csv",
            "results/colmenarez-slice-20261215/full/comparison.csv",
        ],
        "plot_relative_tolerance": REL_TOL,
        "family_size": 362,
        "familywise_alpha": 0.05,
        "bonferroni_point_alpha": ALPHA_FAMILY,
        "author_denominator_scenarios": [10_000_000, 40_000_000],
        "method": {
            "test": "独立二项同率条件超几何 Fisher 概率排序双侧",
            "large_support": "支持宽度超过20000时报告有效保守上界p=1",
            "multiplicity": "预先固定362点 Bonferroni，逐点阈值0.05/362",
        },
        "selection_strata": {
            "unselected_two_batch_grid_points": len(details),
            "residual_selected_followups": followups,
            "followup_selection_warning": "累计数含双批和追样各一次，四处追样 p 仅作选择后诊断",
        },
        "target_rotated_ME_d11_i5": target,
        "paper_reproduced": False,
        "details_file": "comparison.csv",
    }, details


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    metrics, rows = run()
    out.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n")
    with out.with_name("comparison.csv").open("w", newline="") as f:
        fields = list(dict.fromkeys(name for row in rows for name in row))
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out} and {out.with_name('comparison.csv')} ({len(rows)} points)")


if __name__ == "__main__":
    main()
