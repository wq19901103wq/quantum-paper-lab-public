#!/usr/bin/env python3
"""Fixed-grid phase diagnosis for Shor–Smolin Table II."""

import argparse, csv, json, math, statistics, itertools
from fractions import Fraction as F
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ROOTS = BASE / "results/shor-smolin-20261217/comparison.csv"
POINTS = BASE / "results/shor-smolin-20261217/figure-points.csv"
SPAN = 2033 - 572
FSPAN = F(55, 10000)
STEPS = [
    ("decimal_1e-4", F(1, 10000)),
    *[(f"binary_2^-{i}", F(1, 2**i)) for i in (13, 14, 15)],
    ("figure3_eps_x_step", FSPAN / SPAN),
]


def rounded(x):
    return F(math.floor(x * 10000 + F(1, 2)), 10000)


def next_point(r, phase, h):
    return r + ((phase - r) % h or h)


def coverage(roots, papers, h):
    cuts = {F(0), h}
    for k, r in roots.items():
        cuts.add(r % h)
        for d in (-1, 1):
            cuts.add((papers[k] + F(d, 20000)) % h)
    cuts = sorted(cuts)
    probes = sorted((set(cuts) | {(a + b) / 2 for a, b in zip(cuts, cuts[1:])}) - {h})
    masks = {}
    for phase in probes:
        mask = tuple(
            k for k, r in roots.items() if rounded(next_point(r, phase, h)) == papers[k]
        )
        masks.setdefault(mask, phase)
    maxrows = min(masks, key=lambda m: (-len(m), m))
    conflict = next(
        (
            sub
            for n in range(1, len(roots) + 1)
            for sub in itertools.combinations(roots, n)
            if not any(set(sub) <= set(m) for m in masks)
        ),
        (),
    )
    witness = masks[maxrows]
    rows = []
    for k, r in roots.items():
        val = next_point(r, witness, h)
        x = rounded(val)
        rows.append(
            dict(
                k=k,
                paper=papers[k],
                continuous_root=r,
                first_positive_grid=val,
                rounded_value=x,
                delta_from_printed=x - papers[k],
                matches=x == papers[k],
            )
        )
    return dict(
        step=h,
        max_coverage=len(maxrows),
        max_rows=maxrows,
        minimum_conflict_rows=conflict,
        phase_witness=witness,
        exact_phase=str(witness),
        distinct_masks=len(masks),
        per_row_at_witness=rows,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(ROOTS.read_text().splitlines()))
    roots = {int(x["condition"].split("=")[1]): F(x["calculated"]) for x in rows}
    papers = {int(x["condition"].split("=")[1]): F(x["paper"]) for x in rows}
    pts = list(csv.DictReader(POINTS.read_text().splitlines()))
    spacings = {}
    dx = []
    for k in sorted({int(x["k"]) for x in pts}):
        xs = sorted({float(x["x"]) for x in pts if int(x["k"]) == k})
        steps = [b - a for a, b in zip(xs, xs[1:])]
        spacings[k] = dict(
            min=min(steps),
            median=statistics.median(steps),
            max=max(steps),
            count=len(steps),
        )
        dx.extend(steps)
    results = []
    for name, h in STEPS:
        q = coverage(roots, papers, h)
        q["name"] = name
        if name.startswith("figure3"):
            q.update(
                observed_eps_dx_min=min(dx),
                observed_eps_dx_median=statistics.median(dx),
                observed_eps_dx_max=max(dx),
                grid_step_in_eps_units=h / FSPAN * SPAN,
                per_curve_eps=spacings,
                figure_grid_matches_observed_point_spacing=all(d == 1 for d in dx),
            )
        results.append(q)
    out = {
        "paper": "Shor & Smolin, arXiv:quant-ph/9604006v2, Table II p.11; Fig.3 p.13",
        "inputs": {
            "continuous roots": "results/shor-smolin-20261217/comparison.csv",
            "Fig.3 EPS points": "results/shor-smolin-20261217/figure-points.csv",
            "model": "scripts/shor_smolin.py, Table I bilateral XOR; reuse existing roots",
        },
        "rule": "Strict first positive grid point; zero remainder advances a full step; round to four decimals and compare with printed value.",
        "tolerance": 0.00005,
        "grid_results": results,
        "prior_diagnosis": {
            "continuous_root_matches": 9,
            "rows": 14,
            "figure3_points_passed": "609/832",
            "EPS_x_frame": [572, 2033],
            "F_range": [0.8095, 0.815],
        },
        "limitations": [
            "Fixed steps only; continuous step search omitted.",
            "EPS plotted curve is smoothed and uses outside-frame control points; visible point spacing is diagnostic, not proof of raw sample grid.",
        ],
    }
    dest = Path(a.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        json.dumps(out, default=float, indent=2, ensure_ascii=False) + "\n",
        encoding="utf8",
    )
    with dest.with_name("comparison.csv").open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "grid",
                "step",
                "max_coverage",
                "max_rows",
                "minimum_conflict_rows",
                "phase_witness_exact",
                "observed_eps_dx_min",
                "observed_eps_dx_median",
                "observed_eps_dx_max",
                "grid_step_in_eps_units",
                "figure_grid_matches_observed_point_spacing",
            ]
        )
        for x in results:
            w.writerow(
                [
                    x["name"],
                    float(x["step"]),
                    x["max_coverage"],
                    ",".join(map(str, x["max_rows"])),
                    ",".join(map(str, x["minimum_conflict_rows"])),
                    x["exact_phase"],
                    x.get("observed_eps_dx_min", ""),
                    x.get("observed_eps_dx_median", ""),
                    x.get("observed_eps_dx_max", ""),
                    x.get("grid_step_in_eps_units", ""),
                    x.get("figure_grid_matches_observed_point_spacing", ""),
                ]
            )


if __name__ == "__main__":
    main()
