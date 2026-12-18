"""Refit the S1 Concat-Matching threshold with every archived d=7 shot."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

from fit_graphqec_matching import FILES
from graphqec_d5 import HERE, estimate, fit, read

DATA = HERE.parent / "graphqec-pooled-fit-20261218"
EXTRA = HERE.parent / "graphqec-figs1-d7-20261216/metrics.json"
KEY = (7, 0.0045)
LIMITS = (0.0055, 0.0075)
PAPER = 0.005299


def grids(extra):
    """Keep denominators paired with their counts before parity conversion."""
    c = extra["comparison"]
    if (
        (c["d"], c["p"]) != KEY
        or c["method"] != "ConcatMatching"
        or c["shots"] != 400000
        or len(extra["stream_errors"]) != 32
        or sum(extra["stream_errors"]) != c["extra_320k_errors"]
        or c["combined_errors"] != c["old_80k_errors"] + c["extra_320k_errors"]
    ):
        raise ValueError("inconsistent additional batch")
    series = {key: [] for key in ("author", "original", "additional", "pooled")}
    with (HERE / "comparison.csv").open() as f:
        for r in csv.DictReader(f):
            if r["method"] != "ConcatMatching":
                continue
            d, p = int(r["d"]), float(r["p"])
            n = int(r["shots"])
            original = (int(r["errors"]), n)
            author = (int(r["author_errors"]), n)
            additional = pooled = original
            if (d, p) == KEY:
                if original != (c["old_80k_errors"], 80000) or author != (
                    c["author_errors_80k"],
                    80000,
                ):
                    raise ValueError("original counts changed")
                additional = (c["extra_320k_errors"], c["shots"] - n)
                pooled = (c["combined_errors"], c["shots"])
            for name, (errors, shots) in zip(
                series, (author, original, additional, pooled), strict=True
            ):
                y, se = estimate(errors, shots, d)
                series[name].append(
                    dict(
                        d=d,
                        p=p,
                        method=r["method"],
                        errors=errors,
                        shots=shots,
                        y=y,
                        se=se,
                    )
                )
    return series


def author_fit(source, series):
    for filename, h in FILES.items():
        if (
            sha256((source / "graphqec/benchmark" / filename).read_bytes()).hexdigest()
            != h
        ):
            raise ValueError("wrong version of " + filename)
    sys.path.insert(0, str(source.resolve()))
    from graphqec.benchmark.threshold import legacy_fit, per_round_parity, FAMILIES

    if FAMILIES["Color"]["fit_pmax"] != LIMITS[0]:
        raise ValueError("changed threshold window")
    out = {}
    for name, rows in series.items():
        out[name] = []
        for cap in LIMITS:
            selected = [r for r in rows if r["p"] <= cap]
            p = [r["p"] for r in selected]
            d = [r["d"] for r in selected]
            y = per_round_parity([r["errors"] / r["shots"] for r in selected], d)
            out[name].append(legacy_fit(p, [(3 * x * x + 1) // 4 for x in d], y))
    return out


def sensitivity(rows):
    selected = [r for r in rows if r["p"] <= LIMITS[0]]
    impacts = []
    for i, r in enumerate(selected):

        def shifted(sign):
            data = selected.copy()
            data[i] = dict(r, y=r["y"] + sign * r["se"])
            return fit(data, "y", LIMITS[0])["p_th"]

        impacts.append(dict(d=r["d"], p=r["p"], effect=(shifted(1) - shifted(-1)) / 2))
    return sorted(impacts, key=lambda r: abs(r["effect"]), reverse=True)


def compare(series, reference):
    rows = []
    for name, grid in series.items():
        (changed,) = [r for r in grid if (r["d"], r["p"]) == KEY]
        for cap, ref in zip(LIMITS, reference[name], strict=True):
            independent = fit(grid, "y", cap)
            diff = independent["p_th"] - ref["p_th"]
            if (
                not ref["ok"]
                or ref["n_points"] != independent["points"]
                or not abs(diff) < 1e-7
            ):
                raise ValueError("solvers disagree")
            delta = ref["p_th"] - PAPER
            rows.append(
                dict(
                    series=name,
                    points=ref["n_points"],
                    p_max=cap,
                    d7_errors=changed["errors"],
                    d7_shots=changed["shots"],
                    d7_per_round=changed["y"],
                    paper=PAPER,
                    threshold=ref["p_th"],
                    delta=delta,
                    within_print=abs(delta) <= 5e-7,
                    solver_delta=diff,
                )
            )
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--source", type=Path, help="Recompute legacy fits with author checkout"
    )
    args = parser.parse_args()
    dest = args.output
    dest.parent.mkdir(exist_ok=True, parents=True)
    series = grids(read(EXTRA))
    reference = (
        author_fit(args.source, series) if args.source else read(DATA / "author.json")
    )
    rows = compare(series, reference)
    if args.source:
        (dest.parent / "author.json").write_text(
            json.dumps(reference, indent=2, allow_nan=False) + "\n"
        )
    result = dict(
        paper="arXiv:2502.19971v2",
        metric="Concat-Matching threshold",
        tolerance=5e-7,
        main_series="pooled",
        main_points=40,
        comparisons=rows,
        pooled_sensitivity=sensitivity(series["pooled"]),
    )
    dest.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with dest.with_name("comparison.csv").open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main()
