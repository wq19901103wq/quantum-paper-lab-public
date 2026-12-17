"""Compare Boozer Fig. 12 polarization photon-number curves (stdlib only)."""

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/boozer-modes-20261216/comparison.csv"
TOL = 0.000118005


def feasible(rows, error, upper):
    poly = [(0.0, 0.0), (upper, 0.0), (upper, upper), (0.0, upper)]
    for row in rows:
        na, nb, y = row["na"], row["nb"], row["paper"]
        for c, d, limit in ((na, nb, y + error), (-na, -nb, error - y)):
            if not poly:
                return []
            out = []
            prev = poly[-1]
            pv = c * prev[0] + d * prev[1] - limit
            for cur in poly:
                cv = c * cur[0] + d * cur[1] - limit
                if (pv <= 0) != (cv <= 0):
                    t = pv / (pv - cv)
                    out.append(
                        (
                            prev[0] + t * (cur[0] - prev[0]),
                            prev[1] + t * (cur[1] - prev[1]),
                        )
                    )
                if cv <= 0:
                    out.append(cur)
                prev, pv = cur, cv
            poly = out
    return poly


def minimax(rows):
    ymax = max(abs(r["paper"]) for r in rows)
    maxna, maxnb = max(r["na"] for r in rows), max(r["nb"] for r in rows)
    upper = (2 * ymax + 1.0) / min(v for v in (maxna, maxnb) if v > 0)
    lo, hi = 0.0, ymax
    for _ in range(70):
        mid = (lo + hi) / 2
        if feasible(rows, mid, upper):
            hi = mid
        else:
            lo = mid
    polygon = feasible(rows, hi, upper)
    a, b = min(
        polygon,
        key=lambda q: (
            max(abs(q[0] * r["na"] + q[1] * r["nb"] - r["paper"]) for r in rows),
            q[0],
            q[1],
        ),
    )
    worst, row = max(
        ((abs(a * r["na"] + b * r["nb"] - r["paper"]), r) for r in rows),
        key=lambda z: z[0],
    )
    point = {k: row[k] for k in ("panel", "x", "paper", "na", "nb") if k in row}
    # Pad the numerical feasibility bracket so reported bounds cover roundoff.
    lower_bound = max(0.0, lo - 1e-12)
    upper_bound = max(hi, worst) + 1e-12
    return {
        "lower_bound": lower_bound,
        "upper_bound": upper_bound,
        "a": a,
        "b": b,
        "worst_abs_error": worst,
        "worst_point": point,
        "within_tolerance": hi <= TOL,
        "points": len(rows),
    }


def main(output):
    with SOURCE.open(newline="") as f:
        rows = [
            {**r, **{k: float(r[k]) for k in ("x", "paper", "na", "nb")}}
            for r in csv.DictReader(f)
        ]
    if len(rows) != 99 or {r["panel"] for r in rows} != {"12c", "12d"}:
        raise ValueError("expected all 99 Fig. 12c,d vertices")
    for row in rows:
        row["mean"] = (row["na"] + row["nb"]) / 2
        for label in ("mean", "na", "nb"):
            pred = row[label]
            row[label + "_delta"] = pred - row["paper"]
            row[label + "_abs_error"] = abs(row[label + "_delta"])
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
    ]
    output.parent.mkdir(parents=True, exist_ok=True)
    out_csv = output.with_name("comparison.csv")
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows({k: r[k] for k in fields} for r in rows)
    metrics = {
        "tolerance": TOL,
        "source": str(SOURCE.relative_to(ROOT)),
        "count": len(rows),
        "coherence_terms_included": False,
        "panels": {},
        "common": {},
    }
    for panel in ("12c", "12d"):
        group = [r for r in rows if r["panel"] == panel]
        metrics["panels"][panel] = {
            "count": len(group),
            "curves": {},
            "nonnegative_weight_minimax": minimax(group),
        }
        for name in ("mean", "na", "nb"):
            worst = max(group, key=lambda r: r[name + "_abs_error"])
            metrics["panels"][panel]["curves"][name] = {
                "max_abs_error": worst[name + "_abs_error"],
                "max_error_point": {k: worst[k] for k in ("x", "paper", name)},
                "within_tolerance": worst[name + "_abs_error"] <= TOL,
                "points_within_tolerance": sum(
                    r[name + "_abs_error"] <= TOL for r in group
                ),
            }
    metrics["common"]["nonnegative_weight_minimax"] = minimax(rows)
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    main(parser.parse_args().output)
