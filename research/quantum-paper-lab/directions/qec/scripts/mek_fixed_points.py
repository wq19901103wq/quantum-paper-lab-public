#!/usr/bin/env python3
"""Exact-rational MEK fixed-point and printed-circuit interval analysis."""

import argparse
import csv
import json
from fractions import Fraction as F
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
INPUT = HERE / "results/mek-printed-20261217/comparison.csv"
PAPER = {
    "accept": [1, -10, 58, -192, 400, -544, 480, -256, 64],
    "first": [0, 0, 9, -56, 160, -256, 240, -128, 32],
    "either": [0, 0, 13, -80, 228, -368, 352, -192, 48],
}
TOL = F(1, 10**12)


def trim(a):
    while len(a) > 1 and not a[-1]:
        a.pop()
    return a


def add(a, b):
    c = [F(0)] * max(len(a), len(b))
    for i, x in enumerate(a):
        c[i] += x
    for i, x in enumerate(b):
        c[i] += x
    return trim(c)


def scale(a, k):
    return trim([x * k for x in a])


def mul(a, b):
    c = [F(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            c[i + j] += x * y
    return trim(c)


def sign_at(poly, x):
    v = F(0)
    for a in reversed(poly):
        v = v * x + a
    return (v > 0) - (v < 0)


def variations(signs):
    s = [v for v in signs if v]
    return sum(a != b for a, b in zip(s, s[1:]))


def roots_unit(poly, bits=90):
    """Descartes suffices for the fixed data. Return isolated intervals in u=2p."""
    changes = variations([(c > 0) - (c < 0) for c in poly])
    if not any(poly) or changes > 1:
        raise ValueError("expected a nonzero polynomial with at most one sign change")
    if not changes:
        return []
    # Positive t excludes the p=0 endpoint. Work in 0<u<1 for bisection.
    left = next(c for c in poly if c)
    a, b = F(0), F(1)
    for _ in range(bits):
        m = (a + b) / 2
        sign = sign_at(poly, m / (1 - m))
        if not sign:
            return [(m, m, 1)]
        if left * sign > 0:
            a = m
        else:
            b = m
    return [(a, b, 1)]


def bernstein_to_t(coeff):
    # denominator [2(1+t)]^10; numerator sum c_w t^w(2+t)^(10-w)
    out = [F(0)] * 11
    for w, c in enumerate(coeff):
        for j in range(11 - w):
            out[w + j] += c * comb(10 - w, j) * 2 ** (10 - w - j)
    return trim(out)


def fixed_poly(err, acc):
    a, e = bernstein_to_t(acc), bernstein_to_t(err)
    # e(p)-p has numerator 2(1+t)E(t)-tA(t), positive denominator.
    return add(mul([F(2), F(2)], e), scale([F(0)] + a, -1))


def canonical(value):
    f = F(value)
    # Remove only sub-tolerance roundoff, then recover the small exact rationals
    # present in enumerated probabilities.
    near = f.limit_denominator(4096)
    return near if abs(f - near) <= TOL else f


def load_rows():
    with INPUT.open(newline="") as f:
        rows = list(csv.DictReader(f))
    grouped = {}
    for r in rows:
        w, m = int(r["weight"]), r["metric"]
        grouped.setdefault(w, {})[m] = r
    if (
        len(rows) != 44
        or len(grouped) != 11
        or any(
            set(v) != {"accept", "first", "second", "either"} for v in grouped.values()
        )
    ):
        raise ValueError("input CSV must contain all 44 weight/metric rows")
    cols = {
        name: {key: [] for key in ("accept", "first", "second", "either")}
        for name in ("paper_coefficient", "fig4_coefficient", "printed_b3_coefficient")
    }
    audit = []
    for w in range(11):
        for metric in ("accept", "first", "second", "either"):
            r = grouped[w][metric]
            for col in cols:
                cols[col][metric].append(canonical(r[col]))
            audit.append(
                {
                    "weight": w,
                    "metric": metric,
                    "paper": str(cols["paper_coefficient"][metric][-1]),
                    "fig4": str(cols["fig4_coefficient"][metric][-1]),
                    "printed_b3": str(cols["printed_b3_coefficient"][metric][-1]),
                }
            )
    return cols, audit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    cols, audit = load_rows()
    # Independently recover each §III power polynomial in weight basis and
    # demand agreement with every row of the paper_coefficient input column.
    paper_expected = {}
    for key, power in PAPER.items():
        paper_expected[key] = [
            sum(
                F(power[j]) * comb(10 - j, w - j)
                for j in range(min(w, len(power) - 1) + 1)
                if j < len(power)
            )
            for w in range(11)
        ]
    row_mismatch = []
    for key, arr in paper_expected.items():
        for w, (actual, expected) in enumerate(
            zip(cols["paper_coefficient"][key], arr)
        ):
            if abs(actual - expected) > TOL:
                row_mismatch.append(
                    {
                        "weight": w,
                        "metric": key,
                        "csv": str(actual),
                        "section_iii": str(expected),
                    }
                )
    # Threshold is the nonzero interior fixed point of §III single-output e(p)=p.
    th_poly = fixed_poly(
        cols["paper_coefficient"]["first"], cols["paper_coefficient"]["accept"]
    )
    fig4 = cols["fig4_coefficient"]
    if row_mismatch or fig4 != cols["paper_coefficient"]:
        raise ValueError("the Fig. 4 and Section III coefficients disagree")
    if any(min(c["accept"]) < 0 or c["accept"][0] <= 0 for c in cols.values()):
        raise ValueError("positive acceptance not certified")
    threshold_roots = roots_unit(fixed_poly(fig4["first"], fig4["accept"]))
    if threshold_roots != roots_unit(th_poly) or len(threshold_roots) != 1:
        raise ValueError("threshold is not uniquely identified")
    # Full interval test of literal printed b3: all real roots of e(p)-p, separately
    # for first, second, and either. The binomial-weight coefficients are exact fractions.
    printed = cols["printed_b3_coefficient"]
    accept = printed["accept"]
    intervals = {}
    for metric in ("first", "second", "either"):
        poly = fixed_poly(printed[metric], accept)
        intervals[metric] = {
            "fixed_point_coefficients_t": [str(c) for c in poly],
            "positive_root_intervals_u": [
                [str(a), str(b), n] for a, b, n in roots_unit(poly)
            ],
            "endpoint_fixed_point_residual_numerators": {
                "p0": str(printed[metric][0]),
                "p_half": str(sum(printed[metric]) - sum(accept) / 2),
            },
            "interior_sign": "positive" if sum(poly) > 0 else "negative",
            "sign_samples_t": [
                str(sum(poly[i] * F(t) ** i for i in range(len(poly))))
                for t in (F(1, 1000), F(1), F(1000))
            ],
        }
    data = {
        "source_paper": "Meier, Eastin, Knill, arXiv:1204.4221v1, Sec. III and Figs. 4, 8b",
        "input_csv": "results/mek-printed-20261217/comparison.csv",
        "input_files": [str(INPUT.relative_to(HERE))],
        "coefficient_recovery": "CSV decimal strings converted to exact Fractions; only values within 1e-12 of denominator<=4096 rational are snapped; all three source columns retained independently.",
        "row_audit": audit,
        "paper_row_mismatches": row_mismatch,
        "threshold": {
            "equation": "Sec. III single-output conditional error e(p)=first(p)/accept(p)=p",
            "sec_iii_power_coefficients": {
                "accept": PAPER["accept"],
                "first": PAPER["first"],
            },
            "root_isolation_u": "u=t/(1+t), t=p/(1/2-p); Descartes rule of signs and 90 exact bisections",
            "root_intervals_u": [[str(a), str(b), n] for a, b, n in threshold_roots],
            "reference_p": 0.089,
            "reference_tolerance": 0.0005,
            "computed_p": None,
            "difference_from_reference": None,
            "comparison_rule": "select the unique interior fixed point in 0<p<1/2",
        },
        "printed_b3_all_interval_test": {
            "equation": "e(p)-p=(error_numerator-p*acceptance_numerator)/acceptance_numerator",
            "roots": intervals,
            "denominator_positive_certificate": "acceptance is a sum of nonnegative exact pattern weights. For 0<=p<1/2 the accepted all-zero pattern contributes (1/4)(1-p)^10>0; at p=1/2 the exact endpoint value is 1/4.",
            "endpoint_checks": {
                "p0_accept": str(accept[0]),
                "p_half_accept": str(sum(accept) / 2**10),
                "error_at_p0": {
                    "first": str(printed["first"][0]),
                    "second": str(printed["second"][0]),
                    "either": str(printed["either"][0]),
                },
                "error_at_p_half": {
                    "first": str(sum(printed["first"]) / 2**10),
                    "second": str(sum(printed["second"]) / 2**10),
                    "either": str(sum(printed["either"]) / 2**10),
                    "first_conditional": str(sum(printed["first"]) / sum(accept)),
                    "second_conditional": str(sum(printed["second"]) / sum(accept)),
                    "either_conditional": str(sum(printed["either"]) / sum(accept)),
                },
            },
            "interpretation": None,
        },
        "tolerance": float(TOL),
        "budget": "exact enumeration inputs retained from the prior run; polynomial root counts are exact rational arithmetic",
        "limitations": [
            "ideal gates and independent resource Y errors only",
            "does not establish which circuit generated the paper's Sec. III curves",
        ],
    }
    a, b, _ = threshold_roots[0]
    p = (a + b) / 4
    data["threshold"]["computed_p"] = float(p)
    data["threshold"]["difference_from_reference"] = float(p - F(89, 1000))
    data["threshold"]["within_tolerance"] = a / 2 >= F(885, 10000) and b / 2 <= F(
        895, 10000
    )
    data["threshold"]["fixed_point_coefficients_t"] = [str(c) for c in th_poly]
    data["printed_b3_all_interval_test"]["interpretation"] = (
        "No interior improving interval: each e(p)-p has no root in (0,1/2) and is positive there."
        if all(
            not intervals[k]["positive_root_intervals_u"]
            and intervals[k]["interior_sign"] == "positive"
            for k in intervals
        )
        else "Additional roots or sign changes require review."
    )
    # Write a compact, replayable 44-row rational comparison table.
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "weight",
                "metric",
                "paper_coefficient",
                "fig4_coefficient",
                "printed_b3_coefficient",
            ]
        )
        for r in audit:
            w.writerow(
                [r["weight"], r["metric"], r["paper"], r["fig4"], r["printed_b3"]]
            )


if __name__ == "__main__":
    main()
