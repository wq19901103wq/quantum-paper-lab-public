"""Read Fig. S1's TCd7 network crosses and replay the endpoint from saved counts."""
import argparse
import csv
import json
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET

from graphqec_d7_endpoint import (COMMIT, INITIAL_SHA, UPDATED_SHA, N, P, SEED,
                                  combine, compare, digest, estimate, verdict)

ARCHIVE = Path(__file__).resolve().parents[1]/"results"
TABLE = ARCHIVE/"graphqec-networks-20261216/comparison.csv"
GRID = tuple(i/2000 for i in range(2, 16))


def markers(svg):
    # Same lower-right log grid as graphqec_d5_nn_compare. Exclude closed diamonds.
    xs, ys, crosses = set(), set(), []
    for path in ET.parse(svg).findall(".//{*}path"):
        stroke = path.get("stroke", "")
        if not stroke.startswith(("rgb(8.13446%, 38.162231%", "rgb(69.018555%")):
            continue
        a, _, _, b, tx, ty = map(float, path.get("transform")[7:-1].split(","))
        data = path.get("d")
        if stroke.startswith("rgb(69."):
            x, y, u, v = map(float, re.findall(r"[-+0-9.e]+", data))
            if x == u and min(ty+b*y, ty+b*v) > 320 and tx+a*x > 330:
                xs.add(tx+a*x)
            if y == v and ty+b*y > 320:
                ys.add(ty+b*y)
        elif ty > 330 and tx > 330 and data.count("M") == 2 and "Z" not in data:
            crosses.append((tx, ty))
    if (len(xs), len(ys), len(crosses)) != (7, 6, 14):
        raise ValueError("wrong grid or TCd7 markers")
    sx = (max(xs)-min(xs))/math.log10(4)
    sy = (max(ys)-min(ys))/5
    for p, (x, y) in zip(GRID, sorted(crosses), strict=True):
        fig_p = .002*10**((x-min(xs))/sx)
        if abs(p-fig_p) > 1e-6:
            raise ValueError("marker off grid")
        yield dict(p=p, figure_p=fig_p, figure=10**(-1-(y-min(ys))/sy), y_pt_per_decade=sy)


def counts(path, updated):
    if digest(path.read_bytes()) != (UPDATED_SHA if updated else INITIAL_SHA):
        raise ValueError("wrong source table")
    p, n, k = (("physical_error_rate", "total_sampled_shots", "failed_logical_qubits")
               if updated else ("p", "sampled shots", "failed qubits"))
    with path.open() as f:
        return {float(r[p]): dict(line=i, shots=int(r[n]), errors=int(r[k]))
                for i, r in enumerate(csv.DictReader(f), 2) if r["profile"] == "[[37,1,7]]"
                and r["decoder"] == "GraphQEC" and int(r["rmax"]) == 6}


def extract(svg, initial, updated, output):
    sources = dict(initial=counts(initial, False), updated=counts(updated, True))
    rows = list(markers(svg))
    for row in rows:
        for name, table in sources.items():
            row.update({name+"_"+k: v for k, v in table[row["p"]].items()})
    with output.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def replay(folder):
    with (folder/"reference.csv").open() as f:
        refs = list(csv.DictReader(f))
    if tuple(float(r["p"]) for r in refs) != GRID:
        raise ValueError("missing or repeated reference point")
    record = json.loads((folder/"blocks.json").read_text())
    m = record["meta"]
    if (m["p"], m["shots"], m["seed"], m["upstream"]) != (P, N, SEED, COMMIT):
        raise ValueError("wrong network sample")
    blocks = combine([(m, record["blocks"])])["blocks"]
    errors = sum(r["errors"] for r in blocks)
    with TABLE.open() as f:
        [table] = [r for r in csv.DictReader(f) if r["d"] == "7" and r["method"] == "GraphQEC"
                   and float(r["p"]) == .005]
    local = {.005: (int(table["errors"]), int(table["shots"])), P: (errors, N)}
    rows = []
    for row in refs:
        p = float(row["p"])
        counts_by_version = {v: {k: int(row[v+"_"+k]) for k in ("line", "errors", "shots")}
                             for v in ("initial", "updated")}
        if p == P:
            metrics = compare(errors, counts_by_version)
            if metrics != json.loads((folder/"metrics.json").read_text()):
                raise ValueError("endpoint metrics disagree with blocks")
        if p not in local:
            continue
        k, n = local[p]
        rate = estimate(k, n, 7)[0]
        figure = float(row["figure"])
        out = dict(p=p, shots=n, errors=k, rate=rate, figure=figure, delta=rate-figure,
                   dy_pt=math.log10(figure/rate)*float(row["y_pt_per_decade"]))
        for version, ref in counts_by_version.items():
            result = verdict(k, n, ref["errors"], ref["shots"], 7)
            for field in ("reference", "delta", "limit", "z", "within"):
                out[version+"_"+field] = result[field]
        rows.append(out)
    return metrics, rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, default=ARCHIVE/"graphqec-d7-endpoint-20261220")
    p.add_argument("--extract", nargs=3, type=Path, metavar=("SVG", "INITIAL", "UPDATED"))
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if not args.extract and not args.output:
        p.error("specify --extract or --output")
    if args.extract:
        args.folder.mkdir(exist_ok=True, parents=True)
        extract(*args.extract, args.folder/"reference.csv")
    if args.output:
        metrics, rows = replay(args.folder)
        args.output.parent.mkdir(exist_ok=True, parents=True)
        args.output.write_text(json.dumps(metrics, indent=2)+"\n")
        with (args.output.parent/"comparison.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
