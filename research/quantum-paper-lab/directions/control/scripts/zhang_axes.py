#!/usr/bin/env python3
"""Fig19: shared unequal quadrature gains, vacuum input; stdlib only."""

import argparse
import csv
import json
import math
from pathlib import Path
import zhang_joint as base
import zhang_gain as gain
from zhang_teleport import victor_variance

EPS = 1e-10
LIMIT = 300000


def two_axis(s, a, optics, gx, gp):
    return 2 / math.sqrt(
        (1 + victor_variance(s, a, optics, gx, "x"))
        * (1 + victor_variance(s, a, optics, gp, "p"))
    )


def span(c, lo, hi):
    a, b, _ = c
    vals = [gain.qat(c, lo), gain.qat(c, hi)]
    if a > 0 and lo <= -b / (2 * a) <= hi:
        vals.append(gain.qat(c, -b / (2 * a)))
    return min(vals) - EPS, max(vals) + EPS


def prepare(recs, bob, xi):
    optics = gain.opt(bob)
    return [
        dict(
            key=f"{n}@{round(p)}",
            paper=y,
            c=gain.qpoly(*base.input_pair(pair, xi), optics),
        )
        for n, p, y, pair in recs
    ]


def exclude(points, limit=LIMIT):
    zero = next(p for p in points if p["key"].endswith("@0"))
    a, b, c = zero["c"]
    # For zero pump Q=2+A*g^2; each other axis is at least 2.
    tail = (
        abs(b) < EPS
        and abs(c - 2) < EPS
        and a > 0
        and 2 * gain.qat(zero["c"], 2) > 4 / (zero["paper"] - base.TOL) ** 2 + EPS
    )
    if not tail:
        raise ArithmeticError("zero-pump bound failed")
    stack = [(0.0, 2.0, 0.0, 2.0)]
    visited = 0
    rejected = {}
    while stack and visited < limit:
        xl, xh, pl, ph = stack.pop()
        visited += 1
        for p in points:
            qxl, qxh = span(p["c"], xl, xh)
            qpl, qph = span(p["c"], pl, ph)
            if min(qxl, qpl) <= 0:
                raise ArithmeticError("non-positive variance bound")
            low = 4 / (p["paper"] + base.TOL) ** 2
            high = 4 / (p["paper"] - base.TOL) ** 2
            if qxl * qpl > high + EPS or qxh * qph < low - EPS:
                rejected[p["key"]] = rejected.get(p["key"], 0) + 1
                break
        else:
            gx, gp = (xl + xh) / 2, (pl + ph) / 2
            values = [
                2 / math.sqrt(gain.qat(p["c"], gx) * gain.qat(p["c"], gp))
                for p in points
            ]
            if all(abs(f - p["paper"]) <= base.TOL for p, f in zip(points, values)):
                return dict(
                    status="feasible",
                    visited=visited,
                    pending=len(stack),
                    witness=dict(
                        gx=gx,
                        gp=gp,
                        max_abs_delta=max(
                            abs(f - p["paper"]) for p, f in zip(points, values)
                        ),
                    ),
                    tail_excluded=tail,
                )
            if max(xh - xl, ph - pl) < 1e-12:
                stack.append((xl, xh, pl, ph))
                break
            if xh - xl >= ph - pl:
                stack.extend([(xl, gx, pl, ph), (gx, xh, pl, ph)])
            else:
                stack.extend([(xl, xh, pl, gp), (xl, xh, gp, ph)])
    return dict(
        status="excluded" if not stack else "unresolved",
        visited=visited,
        pending=len(stack),
        witness=None,
        tail_excluded=tail,
        rejected_by_point=rejected,
    )


def calculate():
    previous, rows = base.calculate()
    _, recs = gain.load()
    cases = {}
    for label, bob, xi in gain.B:
        pts = prepare(recs, bob, xi)
        cases[label] = exclude(pts)
        cases[label]["unity_passed"] = sum(
            abs(2 / gain.qat(p["c"], 1) - p["paper"]) <= base.TOL for p in pts
        )
    return dict(
        source="https://arxiv.org/pdf/quant-ph/0207076v1",
        source_id="kimble-publication-bvfk2-97t92",
        input_sha256=base.DIGEST,
        tolerance=base.TOL,
        axes_input=dict(
            independent_readings_available=False,
            archive_labels=["observed_s", "observed_a", "squeezed", "anti"],
            meaning="measured/theoretical squeezing and antisqueezing; not independent x/p",
            assumption="same (S,A) reused on both axes; zero phase",
        ),
        model="vacuum beta=0; Qj=1+Vj(gj), F=2/sqrt(Qx*Qp)",
        gain_definition="normalized amplitude gain at selected plane; original gx=gp=1",
        baseline=previous["baseline"],
        shared_unequal_gain=cases,
        budget=dict(boxes_per_case=LIMIT, domain=[0, 2], guard=EPS, training_steps=0),
        paper_reproduced=False,
        limitations=[
            "Definitions and vertices reused from archived v1 reading",
            "No independently labelled x/p Fig10 arrays; arbitrary two-axis noise combinations not identified",
            "Gain exclusions apply only to vacuum input, fixed nominal pairs and four separate optical baselines",
            "Fig10 reading-error feasibility in INTERVALS is sensitivity, not original-condition success",
            "COUPLED varies common q,t at unity gain; its exclusion is not a theorem for independent axis noise",
            "No raw author arrays or confirmed author-specific program; Fig10 physical scan remains incomplete",
        ],
    ), rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    metrics, rows = calculate()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    with args.output.with_name("comparison.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=gain.FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(metrics["shared_unequal_gain"]))


if __name__ == "__main__":
    main()
