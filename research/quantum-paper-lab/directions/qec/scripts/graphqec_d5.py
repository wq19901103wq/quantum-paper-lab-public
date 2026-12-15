"""Compare the TCd5 row of Table 1 and the entire Concat-Matching panel of S1."""

import argparse
import csv
import json
import math
from pathlib import Path

from graphqec_color import DATA, ROOT, compare

HERE = DATA.parent / "graphqec-d5-20261216"
METHODS = ("GraphQEC", "ConcatMatching", "BPOSD")
GRID = [i / 2000 for i in range(2, 16)]
DS = (5, 7, 9, 11)


def estimate(k, n, d):
    if not 0 < k < n / 2 or d < 1:
        raise ValueError("expected nonzero logical error below parity saturation")
    q = k / n
    return (1 - (1 - 2 * q) ** (1 / d)) / 2, math.sqrt(q * (1 - q) / (n - 1)) * (
        1 - 2 * q
    ) ** (1 / d - 1) / d


def fit(rows, field, pmax):
    # For fixed beta use independent centered regressors n^beta and
    # n^beta log(p/p_geom). Their covariance vanishes on a complete grid.
    sub = [
        r
        for r in rows
        if r["method"] == "ConcatMatching" and r["d"] in DS and r["p"] <= pmax
    ]
    if sorted((r["d"], r["p"]) for r in sub) != [
        (d, p) for d in DS for p in GRID if p <= pmax
    ]:
        raise ValueError("need a balanced S1 grid")
    N = len(sub)
    lp = [math.log(r["p"]) for r in sub]
    center = sum(lp) / N
    y = [math.log(r[field]) for r in sub]
    avg = sum(y) / N
    sizes = [(3 * r["d"] ** 2 + 1) // 4 for r in sub]

    def solution(beta):
        z = [n**beta for n in sizes]
        mz = sum(z) / N
        x = [v * (logp - center) for v, logp in zip(z, lp)]
        c = sum((v - mz) * (a - avg) for v, a in zip(z, y)) / sum(
            (v - mz) ** 2 for v in z
        )
        b = sum(v * (a - avg) for v, a in zip(x, y)) / sum(v * v for v in x)
        intercept = avg - c * mz
        rss = sum((a - intercept - b * u - c * v) ** 2 for a, u, v in zip(y, x, z))
        return rss, intercept, b, c

    grid = [0.02 + 0.005 * i for i in range(397)]
    j = min(range(len(grid)), key=lambda i: solution(grid[i])[0])
    if j in (0, len(grid) - 1):
        raise ValueError("beta at boundary")
    lo, hi = grid[j - 1], grid[j + 1]
    for _ in range(70):
        a = lo + (hi - lo) / 3
        b = hi - (hi - lo) / 3
        if solution(a)[0] < solution(b)[0]:
            hi = b
        else:
            lo = a
    beta = (lo + hi) / 2
    rss, intercept, b, c = solution(beta)
    threshold = math.exp(center - c / b)
    return dict(
        points=N,
        A=math.exp(intercept),
        alpha=2 * b,
        beta=beta,
        rss=rss,
        p_th=threshold,
        delta=threshold - 0.005299,
        within=abs(threshold - 0.005299) <= 5e-7,
    )


def read(path):
    return json.loads(path.read_text())


def measured(folder):
    runs = {m: read(folder / f"d5-{m}.json") for m in METHODS}
    if runs["GraphQEC"]["dem_sha256"] != runs["ConcatMatching"]["dem_sha256"]:
        raise ValueError("ZX input mismatch")
    for m, r in runs.items():
        if (
            r["method"] != m
            or r["shots"] != 80000
            or r["detectors"] != (54 if m == "BPOSD" else 90)
            or r["upstream"] != runs["GraphQEC"]["upstream"]
            or r["environment"] != runs["GraphQEC"]["environment"]
        ):
            raise ValueError("unexpected TCd5 inputs")
    if sum(runs["BPOSD"]["missing"].values()) != 135:
        raise ValueError("idle target count")
    raw = [r for d in DS for r in read(folder / f"cm-{d}.json")] + read(
        folder / "cm-more.json"
    )
    if sorted((r["d"], r["p"]) for r in raw) != [(d, p) for d in DS for p in GRID]:
        raise ValueError("incomplete or duplicate series")
    for r in raw:
        if (r["d"], r["p"]) == (5, 0.005):
            r["errors"] = runs["ConcatMatching"]["errors"]
        elif (
            len(r["stream_errors"]) * 10000 != r["shots"]
            or sum(r["stream_errors"]) != r["errors"]
        ):
            raise ValueError("stream totals")
        r["method"] = "ConcatMatching"
    for m in ("GraphQEC", "BPOSD"):
        raw.append(dict(d=5, p=0.005, method=m, shots=80000, errors=runs[m]["errors"]))
    return raw


def check_thresholds(folder):
    """S15 has two free slopes for two code sizes. Check the crossing directly."""
    values = read(folder / "thresholds.json")
    with (folder / "threshold-inputs.csv").open() as f:
        inputs = list(csv.DictReader(f))
    if len(inputs) != 132 or len({int(r["line"]) for r in inputs}) != 132:
        raise ValueError("archived inputs")
    for series, record in values.items():
        data = [r for r in inputs if r["series"] == series]
        if (
            len(data) != record["n_points"]
            or abs(record["delta"] - (record["p_th"] - record["printed"])) > 1e-12
        ):
            raise ValueError("inconsistent group")
        if not series.startswith("BBCode"):
            continue
        lines = []
        for n in (72, 144):
            points = [
                (
                    math.log(float(r["p"])),
                    math.log(
                        estimate(
                            int(r["errors"]),
                            int(r["shots"]) * int(r["k"]),
                            int(r["rounds"]),
                        )[0]
                    ),
                )
                for r in data
                if int(r["n"]) == n
            ]
            x, y = zip(*points)
            mx, my = sum(x) / len(x), sum(y) / len(y)
            b = sum((i - mx) * (j - my) for i, j in points) / sum(
                (i - mx) ** 2 for i in x
            )
            lines.append((my - b * mx, b))
        (a, b), (u, v) = lines
        record["direct_crossing"] = math.exp((a - u) / (v - b))
        if abs(record["direct_crossing"] - record["p_th"]) > 1e-7:
            raise ValueError("crossing mismatch")
    return values


def analyze(folder=HERE):
    with (folder / "s1.csv").open() as f:
        points = list(csv.DictReader(f))
    markers = {(int(r["distance"]), round(float(r["p"]), 4)): r for r in points}
    if len(markers) != 56 or len(points) != 56:
        raise ValueError("incomplete plot")
    with (ROOT / "references/graphqec-table1.csv").open() as f:
        table = {
            (int(r["rmax"]) + 1, r["decoder"]): r
            for r in csv.DictReader(f)
            if int(r["k"]) == 1
            and r["profile"] in [f"[[{(3 * d * d + 1) // 4},1,{d}]]" for d in DS]
        }
    rows = []
    for r in sorted(measured(folder), key=lambda r: (r["d"], r["p"], r["method"])):
        d, p, m, n = r["d"], r["p"], r["method"], r["shots"]
        printed = None
        if p == 0.005:
            t = table[d, m]
            if int(t["shots"]) != n or int(t["errors"]) != r.get(
                "initial", int(t["errors"])
            ):
                raise ValueError("Table 1 source mismatch")
            r.update(initial=int(t["errors"]), line=int(t["line"]))
            printed = float(t["mean"])
        x, sx = estimate(r["errors"], n, d)
        y, sy = estimate(r["initial"], n, d)
        z = (x - y) / math.hypot(sx, sy)
        point = dict(
            d=d,
            p=p,
            method=m,
            shots=n,
            line=r["line"],
            author_errors=r["initial"],
            errors=r["errors"],
            initial=y,
            local=x,
            delta=x - y,
            limit=3 * math.hypot(sx, sy),
            z=z,
            within=abs(z) < 3,
            print_value=printed,
            vs_print=x - printed if printed else None,
        )
        if m == "ConcatMatching":
            marker = markers[d, p]
            mx, my = float(marker["p"]), float(marker["per_round"])
            dx = math.log10(mx / p) * float(marker["x_pt_per_decade"])
            dy = math.log10(my / y) * float(marker["y_pt_per_decade"])
            if max(abs(dx), abs(dy)) >= 0.02:
                raise ValueError(("marker disagrees with first release", p, d, dx, dy))
            point.update(figure=my, dx_pt=dx, dy_pt=dy)
        rows.append(point)
    cm = [r for r in rows if r["method"] == "ConcatMatching"]
    tc = [r for r in rows if r["d"] == 5 and r["p"] == 0.005]
    ordered = all(
        [r["method"] for r in sorted(tc, key=lambda r: r[key])] == list(METHODS)
        for key in ("initial", "local")
    )
    d3 = compare()["summary"]["within"]["ConcatMatching"]
    counts = {str(d): sum(r["within"] for r in cm if r["d"] == d) for d in DS}
    stats = dict(
        within_by_distance={"3": d3, **counts},
        s1_within=sum(counts.values()) + d3,
        max_marker_error_pt=max(max(abs(r["dx_pt"]), abs(r["dy_pt"])) for r in cm),
        table1_d5_pass=len(tc) == 3 and ordered and all(r["within"] for r in tc),
        shots_added=sum(r["shots"] for r in rows),
    )
    fits = {
        key: {field: fit(cm, field, pmax) for field in ("initial", "local")}
        for key, pmax in (("all", 0.0075), ("legacy", 0.0055))
    }
    official = read(folder / "author-fit.json")
    for key, results in fits.items():
        for field, s in results.items():
            delta = s["p_th"] - official[key][field]["p_th"]
            if abs(delta) >= 1e-7:
                raise ValueError(("regression disagreement", delta))
            s["vs_author_solver"] = delta
    return dict(
        paper_reproduced=False,
        scope="S1 Concat-Matching and Table 1 TCd5",
        summary=stats,
        fits=fits,
        published_counts=check_thresholds(folder),
        rows=rows,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=dict.fromkeys(k for row in result["rows"] for k in row),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(result["rows"])
    print(result["summary"])
