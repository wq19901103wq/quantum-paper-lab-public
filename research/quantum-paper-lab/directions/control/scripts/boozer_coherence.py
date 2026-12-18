"""Feasibility of an arbitrary two-polarization coherence term (stdlib only)."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/boozer-modes-20261216/comparison.csv"
TOL = 0.000118005


def quadratic_intervals(a, b, c, sense):
    """Intervals on s>=0 satisfying a*s**2+b*s+c >=0 (or <=0)."""
    if sense == "le":
        a, b, c = -a, -b, -c
    cuts = [0.0]
    if abs(a) < 1e-30:
        if abs(b) > 1e-30:
            root = -c / b
            if root > 0:
                cuts.append(root)
    else:
        disc = b * b - 4 * a * c
        if disc >= 0:
            q = math.sqrt(disc)
            for root in ((-b - q) / (2 * a), (-b + q) / (2 * a)):
                if root > 0:
                    cuts.append(root)
    cuts = sorted(set(cuts))
    out = []

    def value(x):
        return a * x * x + b * x + c

    for x in cuts:
        if value(x) >= -1e-13:
            out.append((x, x))
    for i, lo in enumerate(cuts):
        hi = cuts[i + 1] if i + 1 < len(cuts) else math.inf
        probe = (lo + hi) / 2 if math.isfinite(hi) else lo + max(1.0, abs(lo) + 1)
        if value(probe) >= -1e-13:
            out.append((lo, hi))
    out.sort()
    merged = []
    for lo, hi in out:
        if merged and lo <= merged[-1][1] + 1e-13:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def intersect(left, right):
    out = []
    for a, b in left:
        for c, d in right:
            lo, hi = max(a, c), min(b, d)
            if lo <= hi + 1e-13:
                out.append((lo, max(lo, hi)))
    return out


def point_intervals(row, tol=TOL):
    """Feasible s=sqrt(w/(1-w)); phase and coherence magnitude are free."""
    na, nb, y = row["na"], row["nb"], row["paper"]
    root = math.sqrt(max(0.0, na * nb))
    lower, upper = max(0.0, y - tol), y + tol
    # Upper attainable intensity >= lower target; lower attainable <= upper target.
    high = quadratic_intervals(na - lower, 2 * root, nb - lower, "ge")
    low = quadratic_intervals(na - upper, -2 * root, nb - upper, "le")
    parts = intersect(high, low)
    # w=1 is an extra endpoint in the extended s coordinate.
    if lower <= na <= upper and not any(math.isinf(hi) for _, hi in parts):
        parts.append((math.inf, math.inf))
    return parts


def intervals_to_w(parts):
    return [
        [
            (1.0 if math.isinf(lo) else lo * lo / (1 + lo * lo)),
            (1.0 if math.isinf(hi) else hi * hi / (1 + hi * hi)),
        ]
        for lo, hi in parts
    ]


def json_intervals(parts):
    return [
        [None if math.isinf(lo) else lo, None if math.isinf(hi) else hi]
        for lo, hi in parts
    ]


def analyze(rows):
    by_point = [point_intervals(r) for r in rows]
    common = [(0.0, math.inf)]
    for parts in by_point:
        common = intersect(common, parts)
    endpoints = sorted({0.0, math.inf, *(x for p in by_point for ab in p for x in ab)})
    probes = [0.0, math.inf]
    for a, b in zip(endpoints, endpoints[1:]):
        probes.append((a + b) / 2 if math.isfinite(b) else a + max(1.0, a + 1))
        if math.isfinite(b):
            probes.append(b)
    best = 0
    for s in probes:
        best = max(
            best, sum(any(a - 1e-12 <= s <= b + 1e-12 for a, b in p) for p in by_point)
        )
    return {
        "point_intervals_s": [json_intervals(p) for p in by_point],
        "point_intervals_w": [intervals_to_w(p) for p in by_point],
        "common_s": json_intervals(common),
        "common_w": intervals_to_w(common),
        "common_feasible": bool(common),
        "max_covered_points": best,
        "point_count": len(rows),
    }


def norm_coherence_needed(row, tol=TOL):
    base = (row["na"] + row["nb"]) / 2
    cap = math.sqrt(max(0.0, row["na"] * row["nb"]))
    gap = max(0.0, abs(row["paper"] - base) - tol)
    return None if cap == 0 and gap > 0 else (0.0 if cap == 0 else gap / cap)


def main(output):
    with SOURCE.open(newline="", encoding="utf-8") as f:
        rows = [
            {**r, **{k: float(r[k]) for k in ("x", "paper", "na", "nb")}}
            for r in csv.DictReader(f)
        ]
    if len(rows) != 99 or {r["panel"] for r in rows} != {"12c", "12d"}:
        raise ValueError("expected all 99 Fig. 12c,d vertices")
    for r in rows:
        r["mean"] = (r["na"] + r["nb"]) / 2
        for key in ("mean", "na", "nb"):
            r[key + "_delta"] = r[key] - r["paper"]
            r[key + "_abs_error"] = abs(r[key + "_delta"])
        r["equal_weight_min_normalized_coherence"] = norm_coherence_needed(r)
    fields = [
        "panel",
        "x",
        "paper",
        "na",
        "nb",
        "mean",
        "mean_delta",
        "mean_abs_error",
        "na_delta",
        "na_abs_error",
        "nb_delta",
        "nb_abs_error",
        "equal_weight_min_normalized_coherence",
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r[k] for k in fields} for r in rows)
    result = {
        "source": "results/boozer-modes-20261216/comparison.csv",
        "tolerance_absolute": TOL,
        "count": 99,
        "model": "I(w)=w*na+(1-w)*nb+2*sqrt(w*(1-w))*Re(<a†b>); pointwise |<a†b>|<=sqrt(na*nb), phase free",
        "panels": {},
        "combined": {},
        "limitations": [
            "Feasibility does not establish that the authors' physical state has this coherence.",
            "Original curve is pixel-read, and inherited model parameter conventions remain uncertain.",
        ],
    }
    for name, group in [
        (p, [r for r in rows if r["panel"] == p]) for p in ("12c", "12d")
    ] + [("combined", rows)]:
        a = analyze(group)
        maxrow = max(
            group, key=lambda r: r["equal_weight_min_normalized_coherence"] or 0
        )
        a["equal_weight_min_normalized_coherence_max"] = {
            "value": maxrow["equal_weight_min_normalized_coherence"],
            "panel": maxrow["panel"],
            "x": maxrow["x"],
            "paper": maxrow["paper"],
            "na": maxrow["na"],
            "nb": maxrow["nb"],
        }
        a["double_polarization_mean_max_abs_error"] = {
            "value": max(r["mean_abs_error"] for r in group),
            "point": {
                k: max(group, key=lambda r: r["mean_abs_error"])[k]
                for k in ("panel", "x", "paper", "mean")
            },
        }
        if name == "combined":
            result["combined"] = a
        else:
            result["panels"][name] = a
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    main(parser.parse_args().output)
