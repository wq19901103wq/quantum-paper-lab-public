"""Unified, offline comparison of Fern Tables III and IV high level cells."""

import argparse
import csv
import json
from statistics import NormalDist
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
INPUTS = {
    "five": "results/fern-five-cells-20261217/metrics.json",
    "steane_iv": "results/fern-steane-high-20261217/metrics.json",
    "steane_iii": "results/fern-steane-joint-20261218/metrics.json",
}
TOL = 0.0005
EXACT = {
    name: f"results/fern-{name}-20261217/metrics.json"
    for name in ("adaptive", "third", "steane-bits")
}


def finite_levels():
    rows = []
    for name, path in EXACT.items():
        for x in json.loads((HERE / path).read_text())["comparisons"]:
            if name != "adaptive" and x["level"] != 3:
                continue
            if name == "steane-bits":
                t, code = "IV", "steane"
                ref, est, tol = (
                    x["paper_percent"],
                    x["calculated_percent"],
                    x["tolerance_percentage_points"],
                )
            else:
                t = x["table"]
                code = "five-qubit" if x["code"] == "five" else x["code"]
                ref, est, tol = x["paper"], x["calculated"], x["tolerance"]
            ok = abs(est - ref) <= tol
            if ok != x["passed"]:
                raise ValueError(path)
            rows.append(
                dict(
                    table=t,
                    code=code,
                    level=x["level"],
                    source=path,
                    printed=f"{ref:.3f}" if name == "steane-bits" else f"{ref:.8f}",
                    reference_pct=ref,
                    estimate_pct=est,
                    delta_pp=est - ref,
                    tolerance_pp=tol,
                    primary_pass=ok,
                )
            )
    return rows


def load_rows():
    five = json.loads((HERE / INPUTS["five"]).read_text())
    iv = json.loads((HERE / INPUTS["steane_iv"]).read_text())
    iii = json.loads((HERE / INPUTS["steane_iii"]).read_text())
    rows = []
    for x in five["comparisons"]:
        rows.append(
            (
                x["table"],
                "five-qubit",
                x["level"],
                x["paper"],
                x["local_pct"],
                x["se_pp"],
                x["trees"],
            )
        )
    for x in iv["comparisons"]:
        rows.append(
            (
                "IV",
                "steane",
                x["level"],
                iv["printed_percent"][str(x["level"])],
                x["calculated_percent"],
                x["se_pp"],
                None,
            )
        )
    printed = {
        3: "6.268(8)",
        4: "6.269(6)",
        5: "6.270(0)",
        6: "6.270(3)",
        7: "6.270(3)",
    }
    for x in iii["records"]:
        level = x["level"]
        if level in printed:
            rows.append(
                (
                    "III",
                    "steane",
                    level,
                    printed[level],
                    x["estimate_percent"],
                    x["three_se_pp"] / 3,
                    x["trees"],
                )
            )
    return rows


def interval(s):
    a, b = s.split("(")
    digits = b.rstrip(")")
    unit = 10 ** (-len(a.split(".")[1]) - len(digits))
    c = float(a) + int(digits) * unit
    return c - unit / 2, c + unit / 2, c, unit


def build():
    rows = []
    high = load_rows()
    if len(high) != 18:
        raise ValueError("unexpected parenthetical cell count")
    z = NormalDist().inv_cdf(1 - 0.05 / (2 * len(high)))
    for table, code, level, printed, estimate, se, budget in high:
        prefix = float(printed.split("(")[0])
        lo, hi, center, unit = interval(printed)
        delta = estimate - prefix
        # Candidate readings: printed prefix, parenthetical digit rounded as next digit,
        # and the same digit appended by truncation (lower endpoint).
        round_gap = max(lo - estimate, 0, estimate - hi)
        trunc_gap = max(center - estimate, 0, estimate - center - unit)
        width = z * se
        prefix_gap = max(0, abs(delta) - TOL)
        rows.append(
            dict(
                table=table,
                code=code,
                level=level,
                printed=printed,
                source=f"arXiv:quant-ph/0703258v3 p.4 Table {table}",
                reference_pct=prefix,
                estimate_pct=estimate,
                delta_pp=delta,
                se_pp=se,
                budget=budget,
                prefix_abs_delta_pp=abs(delta),
                primary_pass=abs(delta) <= TOL and 3 * se <= TOL,
                rounded_next_center_pct=center,
                rounded_next_lo_pct=lo,
                rounded_next_hi_pct=hi,
                rounded_point_gap_pp=round_gap,
                rounded_gap_over_se=round_gap / se,
                rounded_3se_gap_pp=max(0, round_gap - 3 * se),
                truncated_lo_pct=center,
                truncated_hi_pct=center + unit,
                truncated_gap_pp=trunc_gap,
                truncated_gap_over_se=trunc_gap / se,
                tolerance_pp=TOL,
                bonferroni_lo_pct=estimate - width,
                bonferroni_hi_pct=estimate + width,
                prefix_gap_over_se=prefix_gap / se,
                rounded_overlap=round_gap <= width,
                prefix_overlap=prefix_gap <= width,
                truncated_overlap=(
                    estimate + width >= center and estimate - width < center + unit
                ),
                prefix_delta_over_se=abs(delta) / se,
                three_se_pp=3 * se,
            )
        )
    groups = {}
    for key in ("all", "III", "IV", "five-qubit", "steane"):
        rr = (
            rows
            if key == "all"
            else [x for x in rows if x["table"] == key or x["code"] == key]
        )
        worst = max(rr, key=lambda x: x["rounded_gap_over_se"])
        groups[key] = {
            "cells": len(rr),
            "primary_pass": sum(x["primary_pass"] for x in rr),
            "max_rounded_gap_over_se": worst["rounded_gap_over_se"],
            "worst_cell": f"{worst['table']} {worst['code']} L{worst['level']}",
            "max_prefix_delta_over_se": max(x["prefix_delta_over_se"] for x in rr),
            "rounded_intervals_intersect_3se": sum(
                x["rounded_3se_gap_pp"] == 0 for x in rr
            ),
            "max_truncated_gap_over_se": max(x["truncated_gap_over_se"] for x in rr),
            "max_prefix_gap_over_se": max(x["prefix_gap_over_se"] for x in rr),
            "overlap_with_simultaneous_95": {
                name: sum(x[name + "_overlap"] for x in rr)
                for name in ("prefix", "rounded", "truncated")
            },
        }
    exact = finite_levels()
    full = sorted(rows + exact, key=lambda r: (r["table"], r["code"], r["level"]))
    if [(r["table"], r["code"], r["level"]) for r in full] != [
        (t, c, l)
        for t in ("III", "IV")
        for c in ("five-qubit", "steane")
        for l in range(8)
    ]:
        raise ValueError("missing or duplicate level")
    counts = {
        k: sum(
            r["primary_pass"]
            for r in full
            if k == "all" or r["table"] == k or r["code"] == k
        )
        for k in groups
    }
    return {
        "paper": "Jesse Fern, Correctable noise of quantum error correcting codes under adaptive concatenation",
        "version": "arXiv:quant-ph/0703258v3 (2008-02-27)",
        "locator": "p. 4, Tables III and IV",
        "sources": INPUTS,
        "primary_tolerance_pp": TOL,
        "interpretations": [
            "parenthesis ignored (primary reference prefix)",
            "parenthesis appended as next digit and rounded to the printed place",
            "parenthesis appended as next digit by truncation (lower endpoint)",
        ],
        "high_cells": len(rows),
        "summary": groups,
        "comparisons": full,
        "exact_sources": EXACT,
        "cells": len(full),
        "total_pass": counts,
        "simultaneous_95": dict(
            method="Bonferroni, marginal normal approximation, 18 sampled cells",
            critical=z,
        ),
        "sampling_repeated": False,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    a = ap.parse_args()
    d = build()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(d, indent=2, allow_nan=False) + "\n")
    with a.output.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=list(dict.fromkeys(k for row in d["comparisons"] for k in row)),
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(d["comparisons"])


if __name__ == "__main__":
    main()
