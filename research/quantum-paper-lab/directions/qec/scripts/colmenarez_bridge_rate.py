"""Independent logical-flip diagnostic for the rotated UEA Fig. 5a points."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "results/colmenarez-fig5-20261213"


def probability_interval(a, q, tolerance, physical_p):
    """Solve |a + (1-2a)*k*p - q| <= tolerance for k, with flip prob in [0,1]."""
    vals = (a, q, tolerance, physical_p)
    if (
        not all(math.isfinite(x) for x in vals)
        or not 0 <= a <= 1
        or not 0 <= q <= 1
        or tolerance < 0
        or not 0 < physical_p <= 1
    ):
        raise ValueError("Invalid probability or tolerance")
    slope = (1 - 2 * a) * physical_p
    lo_b, hi_b = max(0.0, q - tolerance), min(1.0, q + tolerance)
    if lo_b > hi_b:
        return []
    if slope == 0:
        return [[0.0, 1.0 / physical_p]] if lo_b <= a <= hi_b else []
    x, y = (lo_b - a) / slope, (hi_b - a) / slope
    lo, hi = max(0.0, min(x, y)), min(1.0 / physical_p, max(x, y))
    return [[lo, hi]] if lo <= hi else []


def intersect(rows):
    rows = [r for r in rows if r["readable"]]
    empty = [r["key"] for r in rows if not r["k_intervals"]]
    if empty:
        return dict(intervals=[], empty_points=empty)
    lo = max(r["k_intervals"][0][0] for r in rows)
    hi = min(r["k_intervals"][0][1] for r in rows)
    return dict(
        intervals=[[lo, hi]] if lo <= hi else [],
        lower=lo,
        upper=hi,
        lower_points=[r["key"] for r in rows if r["k_intervals"][0][0] == lo],
        upper_points=[r["key"] for r in rows if r["k_intervals"][0][1] == hi],
    )


def close(x, y):
    if not math.isclose(float(x), float(y), rel_tol=1e-12, abs_tol=1e-18):
        raise ValueError("Archived inputs disagree: %r != %r" % (x, y))


def analyze(source=SOURCE):
    tables = []
    grid = {(d, i) for d in range(3, 12, 2) for i in range(15)}
    for csv_name, json_name, field in (
        ("comparison.csv", "metrics.json", "points"),
        ("diagnostic.csv", "diagnostic.json", "extra_x"),
    ):
        with (source / csv_name).open(newline="", encoding="utf-8") as f:
            selected = [
                r
                for r in csv.DictReader(f)
                if r["layout"] == "rotated" and r["scheme"] == "UEA"
            ]
        keyed = {(int(r["d"]), int(r["index"])): r for r in selected}
        if len(selected) != 75 or len(keyed) != 75 or set(keyed) != grid:
            raise ValueError("Expected a complete 75-point endpoint grid")
        raw = [
            r
            for r in json.loads((source / json_name).read_text(encoding="utf-8"))[field]
            if r["layout"] == "rotated" and r["scheme"] == "UEA"
        ]
        if len(raw) != 75 or {(r["d"], r["index"]) for r in raw} != grid:
            raise ValueError("Incomplete raw endpoint counts")
        for r in raw:
            saved = keyed[r["d"], r["index"]]
            for name in ("p", "shots", "errors", "pL"):
                close(saved[name], r[name])
            for name, value in zip(("lower95", "upper95"), r["wilson95"]):
                close(saved[name], value)
        tables.append(keyed)

    rows = []
    for (d, i), original in sorted(tables[0].items()):
        extra = tables[1][d, i]
        for name in ("p", "shots", "figure", "half_bar", "journal", "limit"):
            if original[name] != extra[name]:
                raise ValueError("Endpoint reference mismatch: " + name)
        a = int(original["errors"]) / int(original["shots"])
        q = float(original["figure"]) if original["figure"] != "" else None
        p = float(original["p"])
        row = dict(
            key="d%d:i%d" % (d, i),
            d=d,
            index=i,
            physical_p=p,
            readable=q is not None,
            original=a,
            original_shots=int(original["shots"]),
            original_errors=int(original["errors"]),
            extra_x=int(extra["errors"]) / int(extra["shots"]),
            extra_x_shots=int(extra["shots"]),
            extra_x_errors=int(extra["errors"]),
        )
        b = a + (1 - 2 * a) * p
        row.update(predicted=b, predicted_minus_extra_x=b - row["extra_x"])
        if q is not None:
            h, n = float(original["half_bar"]), int(original["shots"])
            tolerance = 3 * math.sqrt(h * h + q * (1 - q) / n) + 0.002 * q
            close(tolerance, original["limit"])
            # For each side, delta = simulation - paper; the table keeps both.
            delta = b - q
            row.update(
                figure=q,
                half_bar=h,
                tolerance=tolerance,
                original_delta=a - q,
                predicted_delta=delta,
                predicted_hit=abs(delta) <= tolerance,
                observed_extra_x_delta=row["extra_x"] - q,
                observed_extra_x_hit=abs(row["extra_x"] - q) <= tolerance,
                k_intervals=probability_interval(a, q, tolerance, p),
            )
        else:
            row.update(
                figure=None,
                half_bar=None,
                tolerance=None,
                original_delta=None,
                predicted_delta=None,
                predicted_hit=None,
                observed_extra_x_delta=None,
                observed_extra_x_hit=None,
                k_intervals=None,
            )
        rows.append(row)

    by_distance = {
        str(d): intersect([r for r in rows if r["d"] == d]) for d in range(3, 12, 2)
    }
    total = intersect(rows)
    return dict(
        model="One independent logical flip after original logical failure, frozen decoder and finite-sample estimates",
        formula="b=a+(1-2*a)*r; r=k*physical_p; 0<=r<=1",
        tolerance="3*sqrt(h*h+q*(1-q)/N_main)+0.002*q; q is the Fig. 5a read-off",
        scope="Diagnostic only; bridge physical X is not assumed equivalent to an independent logical flip.",
        readable=sum(r["readable"] for r in rows),
        unreadable=sum(not r["readable"] for r in rows),
        original_hits=sum(
            abs(r["original_delta"]) <= r["tolerance"] for r in rows if r["readable"]
        ),
        predicted_hits=sum(r["predicted_hit"] for r in rows if r["readable"]),
        observed_extra_x_hits=sum(
            r["observed_extra_x_hit"] for r in rows if r["readable"]
        ),
        global_k_intersection=total,
        by_distance=by_distance,
        source_sha256={
            name: hashlib.sha256((source / name).read_bytes()).hexdigest()
            for name in (
                "comparison.csv",
                "diagnostic.csv",
                "metrics.json",
                "diagnostic.json",
            )
        },
        points=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as f:
        f.write(
            json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
    with args.output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(result["points"][0]), lineterminator="\n"
        )
        writer.writeheader()
        for row in result["points"]:
            writer.writerow(
                dict(
                    row,
                    k_intervals=json.dumps(row["k_intervals"], separators=(",", ":")),
                )
            )
    print(
        json.dumps(
            dict(
                predicted_hits=result["predicted_hits"],
                observed_extra_x_hits=result["observed_extra_x_hits"],
                global_k_intersection=result["global_k_intersection"],
                by_distance=result["by_distance"],
            ),
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
