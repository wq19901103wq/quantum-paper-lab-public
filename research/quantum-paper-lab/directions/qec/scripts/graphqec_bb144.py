"""Aggregate Hu et al. Table 1 BB144 network counts, keeping the pilot out of the budget."""

import argparse
import csv
import math
from pathlib import Path
import re

from graphqec_bb72 import (
    LAB,
    REV,
    TABLE,
    check_hist,
    moments,
    read,
    sha,
    squares,
    write,
)

HERE = LAB / "results/graphqec-bb144-20261216"
BASELINE = LAB / "results/graphqec-bb72-20261216/metrics.json"
STREAMS, BLOCK, TOTAL = 16, 250, 400000


def pack(folder, per_stream):
    data = []
    for rank in range(STREAMS):
        blocks = []
        for i in range(per_stream):
            row = read(folder / f"{rank:02}-{i:02}.json")
            meta = row.pop("meta")
            if i == 0:
                first = meta
            if meta != first:
                raise ValueError("changing input within stream")
            blocks.append(row)
        data.append(dict(meta=first, blocks=blocks))
    return data


def aggregate(data):
    if len(data) != STREAMS:
        raise ValueError("missing stream")
    size = len(data[0]["blocks"])
    if size not in (1, 100):
        raise ValueError("expected 1 or 100 blocks per stream")
    expected = dict(
        n=25000,
        batch=50,
        params=28060337,
        code=REV,
        checkpoint="f8a9408eec3af187bf628fdf9e0555d42d16a760a2f6b46228bf19653e03c7e8",
        dem="4a18334ce67f22d1c170fbc8de02fe8ecf089f25618f77ef5c727f0c1140496f",
        config="40363d583250a8cce671427d06a23ada1ee5b89fb1aa75a85eb2ddaf18dde2b3",
        implementation=sha(LAB / "scripts/sample_graphqec_bb144_nn.py"),
        backend=sha(LAB / "scripts/graphqec_cpu.py"),
        versions=dict(
            numpy="1.26.4",
            stim="1.15.0",
            torch="2.5.1",
            scipy="1.12.0",
            einops="0.8.1",
            safetensors="0.8.0",
        ),
    )
    seen = set()
    hist = [0] * 13
    for rank, stream in enumerate(data):
        meta = stream["meta"]
        if meta != dict(expected, stream=rank, seed=424242 + rank, input=meta["input"]):
            raise ValueError("configuration or stream mismatch")
        if len(stream["blocks"]) != size:
            raise ValueError("unbalanced streams")
        for i, b in enumerate(stream["blocks"]):
            if b["block"] != i:
                raise ValueError("missing or duplicated block")
            for digest in ([meta["input"]] if not i else []) + [b["prediction"]]:
                if not re.fullmatch("[0-9a-f]{64}", digest) or digest in seen:
                    raise ValueError("invalid or duplicate digest")
                seen.add(digest)
            check_hist(b["histogram"], BLOCK)
            hist = [a + b for a, b in zip(hist, b["histogram"])]
    return hist


def compare(h):
    n = sum(h)
    if n not in (BLOCK * STREAMS, TOTAL):
        raise ValueError("unplanned sample size")
    check_hist(h, n)
    with TABLE.open(newline="") as f:
        [row] = [r for r in csv.DictReader(f) if int(r["line"]) == 241]
    if (
        row["profile"],
        row["decoder"],
        int(row["shots"]),
        int(row["errors"]),
        int(row["rmax"]),
    ) != ("[[144,12,12]]", "GraphQEC", TOTAL, 5497, 11):
        raise ValueError("wrong release row")
    bits = sum(i * v for i, v in enumerate(h))
    rate, se = moments(n, bits, sum(i * i * v for i, v in enumerate(h)), 12)
    (ref, lo), (_, hi) = [moments(TOTAL, 5497, v, 12) for v in squares(1273, 5497)]
    narrow, wide = [3 * math.hypot(se, s) for s in (lo, hi)]
    delta = rate - ref
    printed = float(row["mean"])
    verdict = "incomplete"
    if n == TOTAL:
        verdict = (
            "within"
            if abs(delta) < narrow
            else "outside"
            if abs(delta) > wide
            else "undetermined"
        )
    return dict(
        method="GraphQEC",
        shots=n,
        budget=TOTAL,
        local_failed=n - h[0],
        local_bits=bits,
        local=rate,
        local_se=se,
        printed=printed,
        printed_se=float(row["std"]),
        vs_print=rate - printed,
        author=ref,
        author_failed=1273,
        author_bits=5497,
        difference=delta,
        narrow_3se=narrow if n == TOTAL else None,
        wide_3se=wide if n == TOTAL else None,
        verdict=verdict,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--blocks-dir", type=Path)
    p.add_argument("--full", action="store_true")
    args = p.parse_args()
    if args.full and not args.blocks_dir:
        p.error("--full requires --blocks-dir")
    data = (
        pack(args.blocks_dir, 100 if args.full else 1)
        if args.blocks_dir
        else read(HERE / "counts.json")
    )
    hist = aggregate(data)
    net = compare(hist)
    [bp] = [
        x
        for x in read(BASELINE)["comparisons"]
        if x["code"] == 144 and x["method"] == "BPOSD"
    ]
    rows = [net, {key: bp[key] if key != "budget" else 80000 for key in net}]
    path = args.output
    path.parent.mkdir(exist_ok=True, parents=True)
    if args.blocks_dir:
        write(path.with_name("counts.json"), data)
    write(
        path,
        dict(
            status_scope="execution",
            paper_reproduced=False,
            physical_error_rate=0.005,
            cycles=12,
            network_histogram=hist,
            network_shots=sum(hist),
            baseline_reused=True,
            comparisons=rows,
        ),
    )
    with path.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(net), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
