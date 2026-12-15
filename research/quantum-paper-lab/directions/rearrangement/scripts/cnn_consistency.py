#!/usr/bin/env python3
"""CNN 分配论文 Table 1 指标与整数错位数分布的一致性诊断（仅标准库）。"""

import argparse
import csv
import json
from itertools import product
from pathlib import Path

PAPER = "https://doi.org/10.3390/app14177877"
# source, grid n, target side m, test N, accuracy*100, defect_free*100, local_zero_tiers
ROWS = [
    ("paper", 10, 7, 40000, 9963, 8785, False),
    ("paper", 13, 9, 120000, 9893, 6854, False),
    ("paper", 21, 13, 200000, 9724, 445, False),
    ("local", 10, 7, 800, 5762, 0, True),
    ("local", 13, 9, 600, 1436, 0, True),
    ("local", 21, 13, 400, 795, 0, True),
]
CSV_FIELDS = (
    "grid atoms denominator prediction paper_acc_pct paper_defect_free_pct paper_interval_low "
    "paper_interval_high paper_feasible all_four_feasible paper_ge98 paper_ge99 local_acc_pct local_defect_free_pct local_interval_low "
    "local_interval_high local_feasible delta_acc_paper_minus_local_pp "
    "delta_defect_free_paper_minus_local_pp"
).split()


def count_range(N, q):
    """两位小数 half-up 的百分比 q/100 所允许的整数计数区间 [lo, hi]。"""
    return -(-((2 * q - 1) * N) // 20000), -(-((2 * q + 1) * N) // 20000) - 1


def sum_range(N, denom, p):
    """N*denom 个位置上的总体正确率 p/100 所允许的整数错位和区间。"""
    total = N * denom
    return ((19999 - 2 * p) * total) // 20000 + 1, ((20001 - 2 * p) * total) // 20000


def thresholds(denom):
    return tuple((denom * (100 - t)) // 100 for t in (98, 99, 100))


def tier_names(ks):
    if ks[0] == ks[1] == ks[2]:
        return "98=99=100"
    return "99=100" if ks[1] == ks[2] else "distinct"


def analyze(source, grid, m, N, acc, q, zero_tiers):
    M, out = m * m, []
    for dname, denom in (("m2", M), ("n2", grid * grid)):
        ks = thresholds(denom)
        for pred in ("unconstrained", "bijection"):
            n0_lo, n0_hi = count_range(N, q)
            kmin = 1 if pred == "unconstrained" else 2
            if zero_tiers:  # 本地 ge98=ge99=0；N<20000 时 0.00 只许 0 个
                n0_lo = n0_hi = 0
                kmin = max(kmin, ks[0] + 1)
            allowed_lo, allowed_hi = (N - n0_hi) * kmin, (N - n0_lo) * M
            obs_lo, obs_hi = sum_range(N, denom, acc)
            witness = None
            if max(allowed_lo, obs_lo) <= min(allowed_hi, obs_hi):
                for n0 in range(n0_lo, n0_hi + 1):
                    nz = N - n0
                    lo, hi = max(obs_lo, nz * kmin), min(obs_hi, nz * M)
                    if lo <= hi:
                        base, rem = divmod(lo, nz) if nz else (0, 0)
                        w = {"0": n0} if n0 else {}
                        if nz:
                            w[str(base)] = nz - rem
                            if rem:
                                w[str(base + 1)] = rem
                        witness = {
                            k: v
                            for k, v in sorted(w.items(), key=lambda x: int(x[0]))
                            if v
                        }
                        break
            reason = (
                None
                if witness
                else (
                    "observed_error_sum_below_allowed_min"
                    if obs_hi < allowed_lo
                    else "observed_error_sum_above_allowed_max"
                    if obs_lo > allowed_hi
                    else "integer_interval_empty"
                )
            )
            out.append(
                {
                    "source": source,
                    "grid": grid,
                    "atoms": M,
                    "test_samples": N,
                    "denominator": dname,
                    "prediction": pred,
                    "reported_accuracy_pct": acc / 100,
                    "defect_free_pct": q / 100,
                    "observed_error_sum": [obs_lo, obs_hi],
                    "allowed_error_sum": [allowed_lo, allowed_hi],
                    "feasible": witness is not None,
                    "accuracy_interval_pct": [
                        round(100 * (1 - allowed_hi / (N * denom)), 4),
                        round(100 * (1 - allowed_lo / (N * denom)), 4),
                    ],
                    "witness_error_count_freq": witness,
                    "reason": reason,
                }
            )
    return out


# Table 1, percentages in hundredths. Table 2, seconds.
TIERS = {10: (9910, 9844), 13: (9510, 8901), 21: (8780, 5904)}
TIMES = {
    10: (0.0159, 0.0031, 79.73, 15.32, 5.12),
    13: (0.0898, 0.0048, 449.14, 24.38, 18.71),
    21: (1.289, 0.0061, 6445.9, 30.50, 211.3),
}


def joint(n, m, N, accuracy, perfect, mode):
    """All four columns must come from the same histogram of wrong positions."""
    denom = m * m if mode.startswith("atoms") else n * n
    limit = n * n if mode == "all_cells" else m * m
    first = 2 if mode.endswith("bijection") else 1
    # Cumulative counts cut at 0 (perfect), floor(.01D), floor(.02D), D.
    a, b, _ = thresholds(denom)
    bounds = [(0, 0), (first, b), (max(first, b + 1), a), (max(first, a + 1), limit)]
    e0, e1 = sum_range(N, denom, accuracy)
    result = dict(
        grid=n, mode=mode, denominator=denom, N=N, errors_allowed=[e0, e1], witness=None
    )
    ranges = [
        range(lo, hi + 1)
        for lo, hi in (count_range(N, q) for q in (perfect, TIERS[n][1], TIERS[n][0]))
    ]
    for good, high, medium in product(*ranges):
        sizes = (good, high - good, medium - high, N - medium)
        if any(c < 0 or (c and lo > hi) for c, (lo, hi) in zip(sizes, bounds)):
            continue
        minimum = sum(c * lo for c, (lo, hi) in zip(sizes, bounds))
        maximum = sum(c * hi for c, (lo, hi) in zip(sizes, bounds))
        if minimum > e1 or maximum < e0:
            continue
        extra = max(minimum, e0) - minimum
        hist = {}
        for c, (lo, hi) in zip(sizes, bounds):
            if not c:
                continue
            use = min(extra, (hi - lo) * c)
            extra -= use
            q, r = divmod(use, c)
            hist[str(lo + q)] = c - r
            if r:
                hist[str(lo + q + 1)] = r
        if extra:
            raise ValueError("unsatisfied error count")
        result["witness"] = hist
        break
    return result


def compare_archive():
    path = (
        Path(__file__).resolve().parents[1]
        / "results/local-cnn-assignment/metrics.json"
    )
    records = json.loads(path.read_text())["results"]
    out = []
    for r in records:
        n = r["grid"]
        _, _, m, N, acc, perfect, _ = next(
            row for row in ROWS if row[:2] == ("paper", n)
        )
        old = next(row for row in ROWS if row[:2] == ("local", n))
        local = r["position_accuracy_percent"]
        if (
            r["test_samples"] != old[3]
            or round(100 * local) != old[4]
            or any(r[k] != 0 for k in ("ge98", "ge99", "defect_free"))
        ):
            raise ValueError("archived metrics changed")
        best = 100 - (100 - local) * m * m / (n * n)
        t, c, total, cnn, printed = TIMES[n]
        out.append(
            dict(
                grid=n,
                test_size=N,
                paper_position=acc / 100,
                paper_ge98=TIERS[n][0] / 100,
                paper_ge99=TIERS[n][1] / 100,
                paper_perfect=perfect / 100,
                archived_atoms=local,
                grid_upper=best,
                upper_minus_paper_pp=best - acc / 100,
                speedup_print=printed,
                single_ratio=t / c,
                total_ratio=total / cnn,
                single_delta=t / c - printed,
                total_delta=total / cnn - printed,
            )
        )
    return out


def build_payload():
    rows = [r for spec in ROWS for r in analyze(*spec)]
    tiers = []
    for n, m in ((10, 7), (13, 9), (21, 13)):
        for dname, denom in (("m2", m * m), ("n2", n * n)):
            ks = thresholds(denom)
            eff = tuple(0 if x < 2 else x for x in ks)  # bijection 无 k=1
            tiers.append(
                {
                    "grid": n,
                    "denominator": dname,
                    "denom": denom,
                    "max_k_98_99_100": list(ks),
                    "equiv_unconstrained": tier_names(ks),
                    "equiv_bijection": tier_names(eff),
                }
            )
    return {
        "paper": PAPER,
        "source_records": [
            "directions/rearrangement/CNN_COMPARISON.md",
            "directions/rearrangement/CNN_LABEL_TIES_COMPARISON.md",
            "directions/rearrangement/results/local-cnn-assignment/metrics.json",
        ],
        "protocol": "results/cnn-consistency-20261216/protocol.md",
        "rounding": "half-up to 0.01 percentage point using exact integer bounds",
        "test_samples_note": "paper: 20% of 200k/600k/1M datasets (80:20); local: archived test_samples",
        "model_note": "k=misassigned atoms (0..M); unconstrained k>=1; bijection k=0 or 2..M; n2 assumes empty cells correct",
        "joint_table1": [
            joint(n, m, N, acc, q, mode)
            for source, n, m, N, acc, q, _ in ROWS
            if source == "paper"
            for mode in (
                "atoms",
                "atoms_bijection",
                "grid",
                "grid_bijection",
                "all_cells",
            )
        ],
        "archive": compare_archive(),
        "threshold_tiers": tiers,
        "rows": rows,
        "limitations": [
            "rows evaluates accuracy and perfect rate only. joint_table1 adds both intermediate thresholds from the original PDF.",
            "Author data, network configuration, tie-breaking and per-sample outputs are unavailable; not a substitute for training.",
            "n2 denominator model assumes empty cells predicted correctly; it is a hypothesis, not confirmed author scoring code.",
        ],
    }


def write_outputs(output, payload):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    by_key = {
        (r["source"], r["grid"], r["denominator"], r["prediction"]): r
        for r in payload["rows"]
    }
    with output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as fh:
        wr = csv.DictWriter(fh, fieldnames=CSV_FIELDS, lineterminator="\n")
        wr.writeheader()
        for grid in (10, 13, 21):
            for dname in ("m2", "n2"):
                for pred in ("unconstrained", "bijection"):
                    p, l = (
                        by_key[("paper", grid, dname, pred)],
                        by_key[("local", grid, dname, pred)],
                    )
                    pa, la = p["reported_accuracy_pct"], l["reported_accuracy_pct"]
                    pd, ld = p["defect_free_pct"], l["defect_free_pct"]
                    pi, li = p["accuracy_interval_pct"], l["accuracy_interval_pct"]
                    wr.writerow(
                        {
                            "grid": grid,
                            "atoms": p["atoms"],
                            "denominator": dname,
                            "prediction": pred,
                            "paper_acc_pct": pa,
                            "paper_defect_free_pct": pd,
                            "paper_interval_low": pi[0],
                            "paper_interval_high": pi[1],
                            "paper_feasible": p["feasible"],
                            "paper_ge98": TIERS[grid][0] / 100,
                            "paper_ge99": TIERS[grid][1] / 100,
                            "all_four_feasible": next(
                                x["witness"] is not None
                                for x in payload["joint_table1"]
                                if x["grid"] == grid
                                and x["mode"]
                                == (
                                    ("atoms" if dname == "m2" else "grid")
                                    + ("_bijection" if pred == "bijection" else "")
                                )
                            ),
                            "local_acc_pct": la,
                            "local_defect_free_pct": ld,
                            "local_interval_low": li[0],
                            "local_interval_high": li[1],
                            "local_feasible": l["feasible"],
                            "delta_acc_paper_minus_local_pp": round(pa - la, 2),
                            "delta_defect_free_paper_minus_local_pp": round(pd - ld, 2),
                        }
                    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args(argv)
    payload = build_payload()
    write_outputs(args.output, payload)
    for r in payload["rows"]:
        print(
            r["source"],
            r["grid"],
            r["denominator"],
            r["prediction"],
            "feasible=%s" % r["feasible"],
            r["witness_error_count_freq"] if r["feasible"] else r["reason"],
        )
    print("wrote", args.output, "and", args.output.with_name("comparison.csv"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
