"""Recompute the BB rows of Hu et al. Table 1 from whole-shot histograms."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

from graphqec_band import compare, squares

LAB = Path(__file__).resolve().parents[1]
HERE = LAB / "results/graphqec-bb72-20261216"
BP = LAB / "results/graphqec-band-20261215/locked/metrics.json"
TABLE = LAB / "references/graphqec-table1.csv"
REV = "51c40743d9cb83a468c4512e34752ea807f1ce21"
OLD = "93466f4a79ae7596a570ddb54bd7947a0ed9f09b"
# initial_submission full_acc_results.csv, including header: line, failed shots, wrong bits
REF = {
    (72, "GraphQEC"): (227, 1555, 8745),
    (72, "BPOSD"): (10, 6116, 37034),
    (144, "BPOSD"): (31, 3524, 19642),
}


def read(f):
    return json.loads(f.read_text())


def write(f, obj):
    f.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_hist(h, n):
    if len(h) != 13 or any(type(x) is not int or x < 0 for x in h) or sum(h) != n:
        raise ValueError("invalid histogram")


def pack(directory, n):
    meta = {}
    blocks = []
    for i in range(80):
        row = read(directory / f"bb{n}-{i}.json")
        info = row.pop("meta")
        key = str(i // 10 if n == 144 else 0)
        if info != meta.setdefault(key, info):
            raise ValueError("changed input or environment")
        blocks.append(row)
    return {"streams": meta, "blocks": blocks}


def histogram(cache, n, dem):
    streams = cache["streams"]
    blocks = cache["blocks"]
    if len(blocks) != 80 or set(streams) != {
        str(i) for i in range(8 if n == 144 else 1)
    }:
        raise ValueError("incomplete sample")
    expected = dict(
        upstream=REV,
        observables=12,
        dem_sha256=dem,
        implementation=sha(LAB / f"scripts/sample_graphqec_bb{n}.py"),
    )
    if n == 72:
        expected.update(
            detectors=432,
            shots=80000,
            batch_size=125,
            parameters=28032689,
            backend=sha(LAB / "scripts/graphqec_cpu.py"),
            checkpoint="b5b5bb3f64fb9d07887a3c29bef182794f745b77d1f268db80eaf3296445f149",
            config="823c68c28c3df8c0c16193014e3addf05b6ded311f8f5e9cb4bcf9fcd5fef894",
        )
    else:
        expected.update(
            detectors=936,
            shots=10000,
            max_iter=3000,
            osd_order=10,
            backend=sha(LAB / "scripts/sample_graphqec_color.py"),
        )
    inputs = set()
    for rank, s in streams.items():
        if any(s[k] != v for k, v in expected.items()) or s["seed"] != 424242 + int(
            rank
        ):
            raise ValueError("wrong stream or configuration")
        if s["environment"] != streams["0"]["environment"] or not re.fullmatch(
            "[0-9a-f]{64}", s["input_sha256"]
        ):
            raise ValueError("input or environment mismatch")
        inputs.add(s["input_sha256"])
    if len(inputs) != len(streams):
        raise ValueError("duplicate input")
    h = [0] * 13
    for i, b in enumerate(blocks):
        if b["index"] != i or not re.fullmatch("[0-9a-f]{64}", b["predictions_sha256"]):
            raise ValueError("wrong block or missing prediction digest")
        check_hist(b["histogram"], 1000)
        h = [x + y for x, y in zip(h, b["histogram"])]
    return h


def moments(n, total, ss, r):
    """Delta method on K=wrong bits per shot. r is rmax+1."""
    base = 1 - total / (6 * n)
    if not (0 < base <= 1 and n > 1 and n * ss >= total**2):
        raise ValueError("invalid moments")
    scale = base ** (1 / r - 1) / (12 * r)
    return (1 - base ** (1 / r)) / 2, scale * math.sqrt(
        (n * ss - total**2) / (n * n * (n - 1))
    )


def comparison(code, method, h):
    n = 80000
    check_hist(h, n)
    r = {72: 6, 144: 12}[code]
    line, af, at = REF[code, method]
    with TABLE.open(newline="") as f:
        [row] = [v for v in csv.DictReader(f) if int(v["line"]) == line]
    if (
        row["profile"],
        row["decoder"],
        int(row["shots"]),
        int(row["errors"]),
        int(row["rmax"]),
    ) != (f"[[{code},12,{r}]]", method, n, at, r - 1):
        raise ValueError("reference mismatch")
    total = sum(i * v for i, v in enumerate(h))
    local, se = moments(n, total, sum(i * i * v for i, v in enumerate(h)), r)
    low, high = squares(af, at)
    ref, lower = moments(n, at, low, r)
    _, upper = moments(n, at, high, r)
    narrow, wide = [3 * math.hypot(se, x) for x in (lower, upper)]
    diff = local - ref
    verdict = (
        "within"
        if abs(diff) < narrow
        else "outside"
        if abs(diff) > wide
        else "undetermined"
    )
    q = total / (n * 12)
    bit_se = (1 - 2 * q) ** (1 / r - 1) * math.sqrt(q * (1 - q) / (n * 12)) / r
    printed = float(row["mean"])
    return dict(
        code=code,
        method=method,
        shots=n,
        cycles=r,
        source_line=line,
        printed=printed,
        printed_se=float(row["std"]),
        local=local,
        vs_print=local - printed,
        author=ref,
        difference=diff,
        local_se=se,
        author_se_min=lower,
        author_se_max=upper,
        narrow_3se=narrow,
        wide_3se=wide,
        verdict=verdict,
        local_independent_bit_se=bit_se,
        author_csv_se=float(row["csv_std"]),
        author_bits=at,
        local_bits=total,
        author_failed=af,
        local_failed=n - h[0],
        author_block_rate=af / n,
        local_block_rate=(n - h[0]) / n,
        author_bits_per_failed_shot=at / af,
        local_bits_per_failed_shot=total / (n - h[0]) if n != h[0] else None,
        block_rate_delta=(n - h[0] - af) / n,
    )


def audit(current, old):
    if (
        current["revision"] != REV
        or old["revision"] != OLD
        or current["environment"] != old["environment"]
    ):
        raise ValueError("version mismatch")
    c = current["circuits"]
    if c != old["circuits"] or any(
        c[str(n) + "Z"]["physical"] != c[str(n) + "ZX"]["physical"] for n in (72, 144)
    ):
        raise ValueError("different measured circuit or DEM")
    rows = old["stopping"]
    if len(rows) != 8:
        raise ValueError("missing stream")
    for h in rows:
        check_hist(h, 1250)
        if sum(i * v for i, v in enumerate(h)) < 125:
            raise ValueError("first batch did not reach the published stopping target")
    return dict(
        equal_circuits_and_dems=sorted(c),
        physical_Z_ZX_equal=True,
        first_release_bp_shots=sum(map(sum, rows)),
        first_release_bp_wrong_bits=sum(
            sum(i * v for i, v in enumerate(h)) for h in rows
        ),
        first_release_bp_failed=sum(sum(h[1:]) for h in rows),
    )


def calculate(cache, source=HERE):
    cur = read(source / "current.json")
    results = audit(cur, read(source / "release.json"))
    bp = read(BP)["records"][0]
    previous = compare(bp)
    hbp = [
        sum(column) for column in zip(*(x["wrong_bits_histogram"] for x in bp["ranks"]))
    ]
    hist = {(72, "BPOSD"): hbp}
    for n, basis, name in [(72, "ZX", "GraphQEC"), (144, "Z", "BPOSD")]:
        hist[n, name] = histogram(cache[n], n, cur["circuits"][str(n) + basis]["dem"])
    rows = [comparison(*key, hist[key]) for key in REF]
    if (
        previous["verdict"] != rows[1]["verdict"]
        or abs(previous["local_per_round"] - rows[1]["local"]) > 1e-15
    ):
        raise ValueError("BB72 BP baseline changed")
    return dict(
        status_scope="execution",
        paper_reproduced=False,
        training=False,
        new_fixed_shots=160000,
        reference_rate=0.005,
        configuration_checks=results,
        histograms={f"{n}-{m}": h for (n, m), h in hist.items()},
        comparisons=rows,
        within=sum(x["verdict"] == "within" for x in rows),
        missing=["BB144 GraphQEC"],
    ), rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--nn", type=Path)
    p.add_argument("--bp", type=Path)
    p.add_argument("--source", type=Path, default=HERE)
    a = p.parse_args()
    if bool(a.nn) != bool(a.bp):
        p.error("supply both prediction directories or neither")
    caches = {
        n: pack(d, n) if d else read(a.source / f"bb{n}.json")
        for n, d in ((72, a.nn), (144, a.bp))
    }
    result, rows = calculate(caches, a.source)
    out = a.output.parent
    out.mkdir(parents=True, exist_ok=True)
    if a.nn:
        for n, cache in caches.items():
            (out / f"bb{n}.json").write_text(
                json.dumps(cache, separators=(",", ":")) + "\n"
            )
    write(a.output, result)
    with (out / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
