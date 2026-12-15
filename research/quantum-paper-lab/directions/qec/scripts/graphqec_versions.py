"""Compare TCd3 decoding releases and full-circuit Z readout with Table 1."""

import argparse
import csv
from hashlib import sha256
import json
import math
from pathlib import Path

from graphqec_color import DATA, compare, estimate, rate

HERE = DATA.parent / "graphqec-versions-20261216"
VERSIONS = ("2.2.8", "2.3.4", "2.3.6")
GRID = [i / 2000 for i in range(2, 16)]


def grid(rows):
    points = {r["p"]: r for r in rows}
    if len(rows) != len(GRID) or sorted(points) != GRID:
        raise ValueError("duplicate or missing point")
    return points


def probability(row):
    """Propagate independent faults over 12 detector bits and 1 logical bit."""
    masks, priors = row["masks"], row["priors"]
    if len(masks) != 59 or len(priors) != 59 or len(set(masks)) != 59:
        raise ValueError("unexpected TCd3 graph")
    probs = [1.0] + [0.0] * 8191
    for mask, p in zip(masks, priors):
        if not 0 <= mask < 8192 or not 0 <= p <= 1:
            raise ValueError("invalid mechanism")
        probs = [(1 - p) * x + p * probs[i ^ mask] for i, x in enumerate(probs)]
    if abs(math.fsum(probs) - 1) > 1e-11:
        raise ArithmeticError("normalization")
    return probs


def decode(row):
    raw = bytes.fromhex(row["lookup"])
    if len(raw) != 512:
        raise ValueError("expected 4096 predictions")
    return bytes((x >> i) & 1 for x in raw for i in range(7, -1, -1))


def failure(probs, pred):
    return math.fsum(probs[i + 4096 * (1 - b)] for i, b in enumerate(pred))


def changed(probs, a, b):
    ids = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    return len(ids), math.fsum(probs[i] + probs[i + 4096] for i in ids)


def score(row, value):
    y, sy = estimate(row)
    return (value - y) / sy


def analyze(folder=HERE):
    def read(f):
        return json.loads(f.read_text())

    refs = grid(
        [r for r in read(DATA / "counts.json")["rows"] if r["method"] == "BPOSD"]
    )
    exact = grid(read(DATA / "exact.json"))
    orig = compare()
    old = {r["method"]: r for r in orig["rows"] if r["table1"]}
    full = grid(read(folder / "idle.json"))
    variants = {}
    for k in (1000, 3000):
        for v in VERSIONS:
            data = read(folder / f"{v}-{k}.json")
            if (data["ldpc"], data["limit"], data["stim"]) != (v, k, "1.15.0"):
                raise ValueError("wrong build")
            points = grid(data["rows"])
            if k in variants and points != variants[k]:
                raise ValueError(
                    "version-specific predictions differ, report separately"
                )
            variants[k] = points
    rows = []
    for p in GRID:
        r = refs[p]
        a, b, c = variants[3000][p], variants[1000][p], full[p]
        if a["masks"] != b["masks"] or a["priors"] != b["priors"]:
            raise ValueError("unpaired inputs")
        if (
            c["shots"] != r["shots"]
            or c["shots"] != 80000
            or c["checked"] != 1000
            or c["new"]
            or c["missing"] != {"10": 9, "11": 9, "12": 15}
            or c["detectors"] != 12
        ):
            raise ValueError("unexpected sampling or idle counts")
        base, corrected = probability(a), probability(c)
        pa, pb, pc = map(decode, (a, b, c))
        q = failure(base, pa)
        if (
            sha256(pa).hexdigest() != exact[p]["lookup_sha256"]
            or abs(q - exact[p]["probability"]) >= 1e-11
        ):
            raise ValueError("archived prediction mismatch")
        va, vb, vc = rate(q), rate(failure(base, pb)), rate(failure(corrected, pc))
        n, mass = changed(base, pa, pb)
        x, sx = estimate(c)
        y, sy = estimate(r["original"])
        tol = 3 * math.hypot(sx, sy)
        updated = r["v2"]
        rows.append(
            dict(
                p=p,
                initial=y,
                initial_errors=r["original"]["errors"],
                published_code=estimate(r)[0],
                restored=x,
                errors=c["errors"],
                delta=x - y,
                tolerance=tol,
                z=(x - y) / math.hypot(sx, sy),
                within=abs(x - y) < tol,
                exact_3000=va,
                exact_1000=vb,
                changed_syndromes=n,
                changed_mass=mass,
                exact_restored=vc,
                z_3000=score(r["original"], va),
                z_1000=score(r["original"], vb),
                z_restored=score(r["original"], vc),
                z_sample=score(c, vc),
                v2=estimate(updated)[0] if updated else None,
                z_v2_old=score(updated, va) if updated else None,
                z_v2_restored=score(updated, vc) if updated else None,
            )
        )
    table = []
    for method in ("GraphQEC", "ConcatMatching", "BPOSD"):
        t = old[method]
        if method == "BPOSD":
            new = next(r for r in rows if r["p"] == 0.005)
            val, delta, tol = new["restored"], new["delta"], new["tolerance"]
        else:
            val, delta, tol = t["local"], t["delta"], t["tolerance"]
        table.append(
            dict(
                method=method,
                print_value=t["table1"],
                initial=t["reference"],
                local=val,
                vs_print=val - t["table1"],
                delta=delta,
                tolerance=tol,
                within=abs(delta) < tol,
            )
        )
    stats = {}
    for name in (
        "z",
        "z_3000",
        "z_1000",
        "z_restored",
        "z_sample",
        "z_v2_old",
        "z_v2_restored",
    ):
        vals = [abs(r[name]) for r in rows if r[name] is not None]
        stats[name] = dict(
            points=len(vals), within=sum(v < 3 for v in vals), max_abs=max(vals)
        )
    ordered = all(t["local"] < u["local"] for t, u in zip(table, table[1:]))
    return dict(
        paper_reproduced=False,
        scope="Table 1, [[7,1,3]], full idle noise, released model",
        versions=VERSIONS,
        limits=[1000, 3000],
        shots_added=sum(r["shots"] for r in full.values()),
        table1_original_pass=orig["summary"]["table1_pass"],
        table1_full_idle_pass=ordered and all(t["within"] for t in table),
        table1=table,
        statistics=stats,
        rows=rows,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--data", type=Path, default=HERE)
    args = parser.parse_args()
    result = analyze(args.data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with args.output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=result["rows"][0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])
    print(result["statistics"], result["table1"])


if __name__ == "__main__":
    main()
