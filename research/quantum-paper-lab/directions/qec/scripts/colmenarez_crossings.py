"""Compare adjacent-distance curve crossings on the fixed Colmenarez grid."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXACT = ROOT / "results/colmenarez-exact-20261217/comparison.csv"
S4 = ROOT / "results/colmenarez-mirror-20261215/s4.csv"
PLUS = ROOT / "results/colmenarez-plus-20261215/comparison.csv"
VERSIONS = ("preprint_fig5", "journal_s4")
FIELDS = [
    "version",
    "source",
    "layout",
    "scheme",
    "d_small",
    "d_large",
    "index_left",
    "index_right",
    "p_left",
    "p_right",
    "small_left",
    "large_left",
    "small_right",
    "large_right",
    "difference_left",
    "difference_right",
    "crossing",
    "p_cross",
    "rate_cross",
    "left_robust_sign",
    "right_robust_sign",
]


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def idx(r):
    return r["layout"], r["scheme"], int(r["d"]), int(r["index"])


def readings(rows):
    out = {}
    for r in rows:
        k = idx(r)
        value = (float(r["preprint"]), float(r["journal"]))
        if k in out and out[k] != value:
            raise ValueError(f"conflicting repeated source marker: {k}")
        out[k] = value
    return out


def load():
    local = {idx(r): r for r in read(EXACT)}
    source = readings(read(S4))
    plus = {idx(r): r for r in read(PLUS)}
    if len(local) != 362 or local.keys() != source.keys() or len(plus) != 450:
        raise ValueError("input grid mismatch")
    result = {}
    for k, row in local.items():
        if float(row["paper_rate"]) != source[k][0]:
            raise ValueError(f"preprint reading mismatch: {k}")
        p = plus[k]
        if float(p["p"]) <= 0:
            raise ValueError(f"invalid physical error rate: {k}")
        n, errors = int(row["local_grid_shots"]), int(row["local_grid_errors"])
        if errors < 0 or n <= 0 or errors / n != float(row["local_grid_rate"]):
            raise ValueError(f"fixed-grid count mismatch: {k}")
        half = float(p["half_bar"])
        result[k] = {
            "p": float(p["p"]),
            "local": errors / n,
            "shots": n,
            "paper": dict(zip(VERSIONS, source[k])),
            "half": half,
        }
    return result


def tolerance(point, version):
    q = point["paper"][version]
    n = point["shots"]
    return 3 * math.sqrt(point["half"] ** 2 + q * (1 - q) / n) + 0.002 * q


def crossings(data):
    rows, summaries = [], {}
    for version in VERSIONS:
        for layout in ("rotated", "unrotated"):
            for scheme in ("ME", "UE", "UEA"):
                for d in (3, 5, 7, 9):

                    def usable(key):
                        if key not in data:
                            return False
                        r = data[key]
                        return all(
                            math.isfinite(v) and v > 0
                            for v in (r["paper"][version], r["local"])
                        )

                    valid = [
                        i
                        for i in range(15)
                        if all(
                            usable((layout, scheme, distance, i))
                            for distance in (d, d + 2)
                        )
                    ]
                    missing = [i for i in range(15) if i not in valid]
                    summary_key = f"{version}/{layout}/{scheme}/{d}->{d + 2}"
                    series = {
                        "complete_denominator": 24,
                        "valid_common_indices": valid,
                        "missing_common_indices": missing,
                        "contiguous_intervals": 0,
                        "paper_crossings": 0,
                        "local_crossings": 0,
                        "paper_no_crossing_intervals": 0,
                        "local_no_crossing_intervals": 0,
                        "paper_exact_equal_grid_points": [],
                        "local_exact_equal_grid_points": [],
                        "unique_reverse_case": []
                        if (layout, scheme, d) == ("unrotated", "UE", 9)
                        else None,
                    }
                    for source in ("paper", "local"):
                        seen = set()
                        crossings_n = no_cross = intervals = 0
                        for i in range(14):
                            a, b = [
                                (layout, scheme, distance, i) for distance in (d, d + 2)
                            ]
                            c, e = [
                                (layout, scheme, distance, i + 1)
                                for distance in (d, d + 2)
                            ]
                            if i not in valid or i + 1 not in valid:
                                continue
                            pts = [data[k] for k in (a, b, c, e)]
                            if pts[0]["p"] != pts[1]["p"] or pts[2]["p"] != pts[3]["p"]:
                                raise ValueError(
                                    f"physical error-rate mismatch: {layout}/{scheme}/{d}/{i}"
                                )
                            vals = [
                                x[source][version] if source == "paper" else x["local"]
                                for x in pts
                            ]
                            if any(v <= 0 or not math.isfinite(v) for v in vals):
                                continue
                            intervals += 1
                            g0, g1 = (
                                math.log(vals[0]) - math.log(vals[1]),
                                math.log(vals[2]) - math.log(vals[3]),
                            )
                            equal = []
                            if g0 == 0:
                                equal.append((i, pts[0]["p"], vals[0]))
                            if g1 == 0:
                                equal.append((i + 1, pts[2]["p"], vals[2]))
                            if len(equal) == 2:
                                raise ValueError(
                                    "coincident curves over an interval, not an isolated crossing"
                                )
                            if equal and equal[0][0] in seen:
                                continue
                            for ix, px, rate in equal:
                                seen.add(ix)
                                series[f"{source}_exact_equal_grid_points"].append(
                                    {"index": ix, "p": px, "rate": rate}
                                )
                            if g0 * g1 > 0:
                                no_cross += 1
                                continue
                            if g0 == 0:
                                t = 0.0
                            elif g1 == 0:
                                t = 1.0
                            else:
                                t = g0 / (g0 - g1)
                            p0, p1 = pts[0]["p"], pts[2]["p"]
                            pc = math.exp(
                                math.log(p0) + t * (math.log(p1) - math.log(p0))
                            )
                            r0, r1 = (
                                math.log(vals[0])
                                + t * (math.log(vals[2]) - math.log(vals[0])),
                                math.log(vals[1])
                                + t * (math.log(vals[3]) - math.log(vals[1])),
                            )
                            rc = math.exp((r0 + r1) / 2)
                            ts0 = tolerance(pts[0], version) + tolerance(
                                pts[1], version
                            )
                            ts1 = tolerance(pts[2], version) + tolerance(
                                pts[3], version
                            )
                            robust0 = (
                                "positive"
                                if vals[0] - vals[1] > ts0
                                else "negative"
                                if vals[1] - vals[0] > ts0
                                else "ambiguous"
                            )
                            robust1 = (
                                "positive"
                                if vals[2] - vals[3] > ts1
                                else "negative"
                                if vals[3] - vals[2] > ts1
                                else "ambiguous"
                            )
                            row = dict(
                                version=version,
                                source=source,
                                layout=layout,
                                scheme=scheme,
                                d_small=d,
                                d_large=d + 2,
                                index_left=i,
                                index_right=i + 1,
                                p_left=p0,
                                p_right=p1,
                                small_left=vals[0],
                                large_left=vals[1],
                                small_right=vals[2],
                                large_right=vals[3],
                                difference_left=vals[0] - vals[1],
                                difference_right=vals[2] - vals[3],
                                crossing="exact_grid" if equal else "interpolated",
                                p_cross=pc,
                                rate_cross=rc,
                                left_robust_sign=robust0,
                                right_robust_sign=robust1,
                            )
                            rows.append(row)
                            crossings_n += 1
                            if series["unique_reverse_case"] is not None:
                                series["unique_reverse_case"].append(row)
                        series["contiguous_intervals"] = intervals
                        series[f"{source}_crossings"] = crossings_n
                        series[f"{source}_no_crossing_series"] = int(crossings_n == 0)
                        series[f"{source}_no_crossing_intervals"] = no_cross
                    summaries[summary_key] = series
    for key, series in summaries.items():
        group = [
            r
            for r in rows
            if f"{r['version']}/{r['layout']}/{r['scheme']}/{r['d_small']}->{r['d_large']}"
            == key
        ]
        if series["paper_crossings"] == series["local_crossings"] == 1:
            hits = {r["source"]: r["p_cross"] for r in group}
            series["delta_p"] = hits["local"] - hits["paper"]
    return rows, summaries


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    output = Path(parser.parse_args().output)
    data = load()
    rows, summaries = crossings(data)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.with_name("comparison.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    metrics = {
        "paper_id": "arxiv:2601.05113",
        "inputs": [str(p.relative_to(ROOT)) for p in (EXACT, S4, PLUS)],
        "series_denominator_per_version": 24,
        "series": summaries,
        "crossing_rows": len(rows),
        "selected_followup_used": False,
        "pointwise_tolerance_reference": "3*sqrt(h^2+q*(1-q)/N)+0.002*q; crossing tolerance is not defined",
        "rows_file": "comparison.csv",
        "paper_reproduced": False,
    }
    output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"wrote {output} and {output.with_name('comparison.csv')} ({len(rows)} crossings)"
    )


if __name__ == "__main__":
    main()
