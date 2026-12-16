"""Reconstruct the two classical color-code columns in Hu et al., Table 1."""

import argparse
import csv
import json
import math
from pathlib import Path
import re

from graphqec_d5 import ROOT, DATA, HERE as D5, estimate

HERE = DATA.parent / "graphqec-bp-20261216"
UPSTREAM = "51c40743d9cb83a468c4512e34752ea807f1ce21"
DISTANCES = (3, 5, 7, 9, 11)
ENVIRONMENT = dict(
    stim="1.15.0", ldpc="2.3.6", numpy="1.26.4", torch="2.5.1", scipy="1.12.0"
)


def read_rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def one(rows):
    (row,) = rows
    return row


def reference(d, method):
    profile = f"[[{(3 * d * d + 1) // 4},1,{d}]]"
    return one(
        r
        for r in read_rows(ROOT / "references/graphqec-table1.csv")
        if r["profile"] == profile and r["decoder"] == method
    )


def compare(d, method, shots, errors):
    ref = reference(d, method)
    if int(ref["k"]) != 1 or int(ref["rmax"]) != d - 1 or shots != int(ref["shots"]):
        raise ValueError("wrong code, rounds or sampling budget")
    count = int(ref["errors"])
    initial, s0 = estimate(count, shots, d)
    local, s1 = estimate(errors, shots, d)
    printed = float(ref["mean"])
    # The release CSV uses N. The fixed two-sample comparison uses N-1.
    csv_se = s0 * math.sqrt((shots - 1) / shots)
    if abs(printed - initial) > float(ref["tolerance"]) or not math.isclose(
        csv_se, float(ref["csv_std"]), rel_tol=1e-10
    ):
        raise ValueError("inconsistent published data")
    combined = math.hypot(s0, s1)
    diff = local - initial
    return dict(
        d=d,
        p=0.005,
        method=method,
        shots=shots,
        line=int(ref["line"]),
        author_errors=count,
        errors=errors,
        print_value=printed,
        print_std=float(ref["std"]),
        local=local,
        vs_print=local - printed,
        initial=initial,
        delta=diff,
        author_csv_se=csv_se,
        initial_se=s0,
        local_se=s1,
        limit=3 * combined,
        z=diff / combined,
        within=abs(diff) <= 3 * combined,
    )


def validate_geometry(d, row):
    n = (3 * d * d + 1) // 4
    m = (n - 1) // 2
    missing = row["missing"]
    if row["detectors"] != m * (d + 1) or set(map(int, missing)) != set(
        range(n + m, 2 * n - 1)
    ):
        raise ValueError("wrong detector or idle target set")
    if any(type(k) is not int or k not in (d, 3 * d, 5 * d) for k in missing.values()):
        raise ValueError("unexpected number of omitted CX-layer idle operations")
    return sum(missing.values())


def combine(d, streams):
    if len(streams) != 8 or sorted(r["rank"] for r in streams) != list(range(8)):
        raise ValueError("need eight distinct ranks")
    proof = streams[0]
    for r in streams:
        if (
            r["d"] != d
            or r["shots"] != 10000
            or r["seed"] != 424242 + r["rank"]
            or r["upstream"] != UPSTREAM
            or r["environment"] != ENVIRONMENT
            or r["dem_sha256"] != proof["dem_sha256"]
            or r["missing"] != proof["missing"]
            or type(r["errors"]) is not int
            or not 0 <= r["errors"] <= r["shots"]
        ):
            raise ValueError("inconsistent BP-OSD streams")
        validate_geometry(d, r)
    for field in ("dem_sha256", "input_sha256", "predictions_sha256"):
        hashes = {r[field] for r in streams}
        if len(hashes) != (1 if field == "dem_sha256" else 8) or not all(
            re.fullmatch("[a-f0-9]{64}", h) for h in hashes
        ):
            raise ValueError("invalid or duplicate stream data")
    return sum(r["errors"] for r in streams), validate_geometry(d, proof)


def bp(d, folder):
    if d == 3:
        r = one(
            x
            for x in json.loads(
                (DATA.parent / "graphqec-versions-20261216/idle.json").read_text()
            )
            if x["p"] == 0.005
        )
    elif d == 5:
        r = json.loads((D5 / "d5-BPOSD.json").read_text())
        if (
            r["upstream"] != UPSTREAM
            or r["method"] != "BPOSD"
            or any(r["environment"][k] != v for k, v in ENVIRONMENT.items())
        ):
            raise ValueError("wrong archived BP-OSD configuration")
    else:
        return combine(
            d, [json.loads(f.read_text()) for f in sorted(folder.glob(f"d{d}-*.json"))]
        )
    if r["shots"] != 80000:
        raise ValueError("wrong archived budget")
    return r["errors"], validate_geometry(d, r)


def archived(d, method):
    if d > 5 and method != "ConcatMatching":
        raise ValueError("this result needs new data")
    rows = read_rows((DATA if d == 3 else D5) / "comparison.csv")
    r = one(
        x
        for x in rows
        if int(x.get("d", 3)) == d and float(x["p"]) == 0.005 and x["method"] == method
    )
    result = compare(d, method, int(r["shots"]), int(r["errors"]))
    if result["author_errors"] != int(r["author_errors"]) or not math.isclose(
        result["local"], float(r["local"]), abs_tol=1e-14
    ):
        raise ValueError("archived result disagrees with Table 1")
    return result


def analyze(folder=HERE):
    rows = []
    missing = {}
    for d in DISTANCES:
        count, missing[str(d)] = bp(d, folder)
        rows.extend([compare(d, "BPOSD", 80000, count), archived(d, "ConcatMatching")])
    return dict(
        paper_reproduced=False,
        upstream=UPSTREAM,
        new_shots=240000,
        reused_shots=560000,
        restored_idle_targets=missing,
        within=sum(r["within"] for r in rows),
        comparison=rows,
    )


def save(result, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    with output.with_name("comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(result["comparison"][0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(result["comparison"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=HERE)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    save(analyze(args.data), args.output)
