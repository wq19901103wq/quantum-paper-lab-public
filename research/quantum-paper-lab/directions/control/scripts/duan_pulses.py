#!/usr/bin/env python3
"""Duan–Kimble pulse-count diagnostic; Python standard library only."""

import argparse
import csv
import json
import math
from pathlib import Path

CASES = [
    {
        "n": 10,
        "m_paper": 50,
        "eta": 0.70,
        "p_text": 0.018,
        "p_tol": 0.0005,
        "mean_text": 56,
        "mean_tol": 0.5,
    },
    {
        "n": 5,
        "m_paper": 10,
        "eta": 0.20,
        "p_text": 0.00019,
        "p_tol": 0.000005,
        "mean_text": 5400,
        "mean_tol": 50,
    },
]


def comb(n, k):
    return math.comb(n, k) if 0 <= k <= n else 0


def probabilities(n, m, eta):
    """Closed forms and two independent occupancy-count evaluations."""
    if 2 * m < n:
        return None
    denom = (2 * m) ** n
    falling = math.prod(range(2 * m - n + 1, 2 * m + 1))
    no_collision = falling / denom
    p_print = eta**n * no_collision * (1 - 2 ** (1 - n))
    ways = math.factorial(n) * (comb(2 * m, n) - 2 * comb(m, n))
    if ways != math.factorial(n) * sum(
        comb(m, k) * comb(m, n - k) for k in range(1, n)
    ):
        raise ValueError("polarization count mismatch")
    p_combo = eta**n * ways / denom

    # DP over photons and occupied horizontal/vertical paths; counts ordered paths.
    dp = {(0, 0): 1}
    for _ in range(n):
        nxt = {}
        for (h, v), count in dp.items():
            if h < m:
                nxt[h + 1, v] = nxt.get((h + 1, v), 0) + count * (m - h)
            if v < m:
                nxt[h, v + 1] = nxt.get((h, v + 1), 0) + count * (m - v)
        dp = nxt
    dpways = sum(count for (h, v), count in dp.items() if h and v)
    if dpways != ways:
        raise ValueError("occupancy count mismatch")
    p_dp = eta**n * dpways / denom
    return {
        "inclusive": eta**n * no_collision,
        "printed": p_print,
        "occupancy": p_combo,
        "dp": p_dp,
        "crosscheck_abs": abs(p_combo - p_dp),
    }


def assess(case, model, m):
    p = probabilities(case["n"], m, case["eta"])[model]
    mean = 1 / p
    p_ok = abs(p - case["p_text"]) <= case["p_tol"]
    mean_ok = abs(mean - case["mean_text"]) <= case["mean_tol"]
    return {
        "m": m,
        "probability": p,
        "mean_attempts": mean,
        "probability_delta": p - case["p_text"],
        "mean_delta": mean - case["mean_text"],
        "probability_ok": p_ok,
        "mean_ok": mean_ok,
        "joint_ok": p_ok and mean_ok,
    }


def run():
    results = []
    rows = []
    for c in CASES:
        hi = c["p_text"] + c["p_tol"]
        first = (c["n"] + 1) // 2
        # p(M) is nondecreasing: each path's collision-free event grows with M;
        # once the p upper tolerance is crossed, no later M can qualify.
        for model in ("printed", "occupancy"):
            all_rows = []
            m = first
            while True:
                row = assess(c, model, m)
                all_rows.append(row)
                if row["probability"] > hi:
                    break
                m += 1
            accepted = [r["m"] for r in all_rows if r["joint_ok"]]
            inspected = sorted(
                set(
                    [
                        first,
                        *accepted,
                        *[x + d for x in accepted for d in (-1, 1)],
                        c["m_paper"] - 1,
                        c["m_paper"],
                        c["m_paper"] + 1,
                    ]
                )
            )
            diagnostics = [assess(c, model, x) for x in inspected if x >= first]
            results.append(
                {
                    "n": c["n"],
                    "eta": c["eta"],
                    "model": model,
                    "paper_m": c["m_paper"],
                    "paper_value": c["p_text"],
                    "probability_tolerance": c["p_tol"],
                    "mean_text": c["mean_text"],
                    "mean_tolerance": c["mean_tol"],
                    "feasible_m_min": first,
                    "enumerated_through": all_rows[-1]["m"],
                    "monotone_cutoff": "p(M) nondecreasing; p at enumerated_through exceeds upper probability tolerance, so all larger M fail",
                    "joint_m_values": accepted,
                    "joint_ranges": ranges(accepted),
                    "diagnostics": diagnostics,
                }
            )
            rows.extend(
                {"n": c["n"], "eta": c["eta"], "model": model, **r} for r in all_rows
            )
    inclusive = [assess(c, "inclusive", c["m_paper"]) for c in CASES]
    return {
        "including_endpoints_at_paper_m": inclusive,
        "title": "Duan–Kimble pp. 3–4: pulse-count compatibility diagnostic",
        "source": "Local formal-text and comparison records; PRL 90, 253601 (2003), pp. 3–4",
        "meaning": "M inversion is a diagnostic, not an asserted author setting.",
        "cases": results,
        "crosscheck": "Occupancy combination formula equals path-by-path DP; maximum absolute difference over enumerated rows is reported below.",
        "max_dp_combination_difference": max(
            probabilities(r["n"], r["m"], r["eta"])["crosscheck_abs"] for r in rows
        ),
        "enumerated_row_count": len(rows),
    }, rows


def ranges(values):
    if not values:
        return []
    out, start, last = [], values[0], values[0]
    for x in values[1:]:
        if x != last + 1:
            out.append([start, last])
            start = x
        last = x
    out.append([start, last])
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    data, rows = run()
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    with target.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["n", "model", "M", "p", "mean_attempts", "joint_ok"])
        for r in rows:
            w.writerow(
                [
                    r["n"],
                    r["model"],
                    r["m"],
                    format(r["probability"], ".10g"),
                    format(r["mean_attempts"], ".10g"),
                    str(r["joint_ok"]).lower(),
                ]
            )


if __name__ == "__main__":
    main()
