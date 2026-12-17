#!/usr/bin/env python3
"""Shared bisection stopping-rule diagnosis for Shor–Smolin Table II."""

import argparse
import csv
import json
from pathlib import Path

from shor_smolin import TABLE_II, conditional_entropy, threshold

BRACKETS = ((0.5, 1.0), (0.8, 0.82), (0.8095, 0.8150))
TOL = 0.00005


def bisect_states(k, bracket):
    lo, hi = bracket
    if not conditional_entropy(k, lo) >= 1 >= conditional_entropy(k, hi):
        raise ValueError(f"k={k} root not bracketed: {bracket}")
    states = []
    for n in range(1, 41):
        mid = (lo + hi) / 2
        if conditional_entropy(k, mid) > 1:
            lo = mid
        else:
            hi = mid
        for rep, f in (("lower", lo), ("midpoint", (lo + hi) / 2), ("upper", hi)):
            s = conditional_entropy(k, f)
            states.append(
                {
                    "iterations": n,
                    "representative": rep,
                    "f": f,
                    "s": s,
                    "entropy_error": abs(s - 1),
                    "yield_error": abs((1 - s) / k),
                }
            )
    return states


def rounded(f):
    return f"{f:.4f}"


def scan(curves):
    def matching(choose):
        hit = []
        for k, paper in TABLE_II:
            state = choose(curves[k])
            if state is not None and rounded(state["f"]) == rounded(paper):
                hit.append(k)
        return hit

    fixed = {n: matching(lambda steps: steps[n - 5]) for n in range(5, 41)}
    best = max(map(len, fixed.values()))
    result = {
        "fixed_best": best,
        "best_rounds": [n for n, h in fixed.items() if len(h) == best],
    }
    for metric in ("entropy_error", "yield_error"):
        # Earliest qualifying iteration is constant on [limit[i],limit[i+1]).
        limits = sorted({0.0} | {s[metric] for path in curves.values() for s in path})
        best = -1
        intervals = []
        for lo, hi in zip(limits, limits[1:] + [None]):
            hits = matching(
                lambda path: next((s for s in path if s[metric] <= lo), None)
            )
            if len(hits) < best:
                continue
            if len(hits) > best:
                best = len(hits)
                intervals = []
            if intervals and intervals[-1][1] == lo and intervals[-1][2] == hits:
                intervals[-1][1] = hi
            else:
                intervals.append([lo, hi, hits])
        result[metric] = {"best": best, "best_intervals_left_closed": intervals}
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    roots = {k: threshold(k) for k, _ in TABLE_II}
    rows, all_states = [], {}
    for bracket in BRACKETS:
        label = f"[{bracket[0]:g},{bracket[1]:g}]"
        for k, paper in TABLE_II:
            states = bisect_states(k, bracket)
            all_states[(label, k)] = states
            eligible = [
                s
                for s in states
                if s["iterations"] >= 5
                and abs(float(rounded(s["f"])) - paper) <= TOL + 1e-12
            ]
            rows.append(
                {
                    "bracket": label,
                    "k": k,
                    "paper": paper,
                    "continuous_root": roots[k],
                    "old_delta": roots[k] - paper,
                    "old_pass": abs(roots[k] - paper) <= TOL,
                    "target_4dp": rounded(paper),
                    "reachable_matches": len(eligible),
                    "first_match_iterations": min(
                        (s["iterations"] for s in eligible), default=""
                    ),
                    "first_match_state": next(
                        (
                            "{}:{}:{}".format(
                                s["iterations"], s["representative"], rounded(s["f"])
                            )
                            for s in eligible
                        ),
                        "",
                    ),
                }
            )

    threshold_scan = {}
    for a, b in BRACKETS:
        label = f"[{a:g},{b:g}]"
        for rep in ("lower", "midpoint", "upper"):
            curves = {
                k: [
                    s
                    for s in all_states[label, k]
                    if s["iterations"] >= 5 and s["representative"] == rep
                ]
                for k, _ in TABLE_II
            }
            threshold_scan[label + "|" + rep] = scan(curves)
    out = {
        "paper": "Shor & Smolin, arXiv:quant-ph/9604006v2, Table II, p.11",
        "model_source": "Table I bilateral-XOR propagation via local scripts/shor_smolin.py",
        "comparison": "four decimal places; absolute difference <= 0.00005",
        "protocol": {
            "brackets": [list(x) for x in BRACKETS],
            "iterations": [5, 40],
            "representatives": ["lower", "midpoint", "upper"],
            "shared_threshold_stop": "same representative, first qualifying iteration from 5 through 40; no stop counts as miss",
        },
        "continuous_roots": {str(k): v for k, v in roots.items()},
        "threshold_scan": threshold_scan,
        "rows": [
            {
                "k": k,
                "paper": paper,
                "continuous_root": roots[k],
                "old_delta": roots[k] - paper,
                "old_pass": abs(roots[k] - paper) <= TOL,
                "brackets": {
                    label: {
                        "reachable_matches": next(
                            r["reachable_matches"]
                            for r in rows
                            if r["k"] == k and r["bracket"] == label
                        ),
                        "first_match_iterations": next(
                            r["first_match_iterations"]
                            for r in rows
                            if r["k"] == k and r["bracket"] == label
                        ),
                        "first_match_state": next(
                            r["first_match_state"]
                            for r in rows
                            if r["k"] == k and r["bracket"] == label
                        ),
                    }
                    for label in (f"[{a:g},{b:g}]" for a, b in BRACKETS)
                },
            }
            for k, paper in TABLE_II
        ],
        "limitations": [
            "Common stopping rules are diagnostic hypotheses, not attribution of the authors' rule.",
            "Four-decimal comparison cannot recover unreported internal precision.",
        ],
    }
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    with dest.with_name("comparison.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
