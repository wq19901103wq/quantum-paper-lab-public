"""BDSW §6.3 sequential trial search and verification of the first successes."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import bdsw_search as original

SOURCE = Path(__file__).with_suffix(".cpp")
HERE = SOURCE.parents[1] / "results/bdsw-sequential-20261218"
BATCHES = ((2026121801, 2**18, 0), (2026121802, 2**31, 16))
BLOCKS = 64
MASK = (1 << 64) - 1


def build(exe):
    args = ["c++", "-O3", "-std=c++17"]
    if sys.platform == "darwin":
        sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
        args.extend(["-isystem", sdk + "/usr/include/c++/v1"])
    subprocess.run(args + [SOURCE, "-o", exe], check=True)


def sample(exe, seed, start, n, limit):
    args = [seed, start, n, limit]
    raw = subprocess.check_output([exe, *map(str, args)], text=True)
    header, *body = [list(map(int, s.split())) for s in raw.splitlines()]
    if header[:4] != args:
        raise ValueError("wrong partition")
    return dict(
        seed=seed,
        start=start,
        trials=n,
        limit=limit,
        steps=header[-1],
        histogram=body,
        cpp_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    )


def check_block(b, seed, start, n, limit):
    if [b[k] for k in ("seed", "start", "trials", "limit", "cpp_sha256")] != [
        seed,
        start,
        n,
        limit,
        hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    ]:
        raise ValueError("changed search parameters or build")
    success = steps = 0
    for d, c, amount, i in b["histogram"]:
        if not (
            0 < c <= d
            and amount > 0
            and start <= i < start + n
            and (not limit or d <= limit)
        ):
            raise ValueError("invalid candidate")
        success += amount
        steps += d * amount
    if (
        success > n
        or (not limit and success != n)
        or steps + limit * (n - success) != b["steps"]
    ):
        raise ValueError("incomplete batch")


def simulate(folder, workers):
    folder.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as td:
        exe = Path(td) / "sample"
        build(exe)

        def block(task):
            seed, n, limit, k = task
            f = folder / f"{seed}-{k}.json"
            args = seed, k * n, n, limit
            b = json.loads(f.read_text()) if f.exists() else sample(exe, *args)
            check_block(b, *args)
            if not f.exists():
                f.with_suffix(".tmp").write_text(json.dumps(b))
                f.with_suffix(".tmp").replace(f)
            return b

        tasks = [(s, n // BLOCKS, l, k) for s, n, l in BATCHES for k in range(BLOCKS)]
        with ThreadPoolExecutor(workers) as pool:
            for i, _ in enumerate(pool.map(block, tasks), 1):
                if not i % 8:
                    print("blocks", i, flush=True)


def gates_for(seed, trial, limit, depth):
    """Independent Python reconstruction of an individual counter stream."""
    counter = ((trial if limit else trial + (1 << 31)) << 32) + seed
    gates = []
    while len(gates) < depth:
        counter += 1
        z = counter * 0x9E3779B97F4A7C15 & MASK
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9 & MASK
        z = (z ^ (z >> 27)) * 0x94D049BB133111EB & MASK
        z ^= z >> 31
        if z < 16:
            continue
        family, pos = divmod(z % 80, 20)
        i, j = divmod(pos, 4)
        if family == 0:
            target = [k for k in range(5) if k != i][j]
            gates.append(("BXOR", i + 1, target + 1))
        else:
            gates.append((original.KINDS[family], i + 1))
    return gates


def compact(b):
    # Keep the joint distribution of short hits, both winners and a
    # fingerprint of each full block. Long individual walks are reproducible.
    hist = b["histogram"]
    short = [row for row in hist if row[0] <= 16]
    best = []
    for priority in (0, 1):
        if hist:
            d, c, _, i = min(hist, key=lambda r: (r[priority], r[1 - priority], r[3]))
            best.append([d, c, i])
    return {
        **{k: v for k, v in b.items() if k != "histogram"},
        "hits": sum(r[2] for r in hist),
        "short": short,
        "best": best,
        "histogram_sha256": hashlib.sha256(json.dumps(hist).encode()).hexdigest(),
    }


def archive(folder):
    data = []
    for seed, n, limit in BATCHES:
        for k in range(BLOCKS):
            b = json.loads((folder / f"{seed}-{k}.json").read_text())
            check_block(b, seed, k * (n // BLOCKS), n // BLOCKS, limit)
            data.append(compact(b))
    return data


def verify(seed, limit, d, c, i):
    gates = gates_for(seed, i, limit, d)
    for t in range(1, d + 1):
        replay = original.replay(5, gates[:t])
        if replay["eq74"] != (t == d) or replay["eq74"] != replay["eq75"]:
            raise ValueError("not first hit")
    if replay["bxor"] != c:
        raise ValueError("wrong cost")
    physical = original.state_check(gates)
    if physical["table1"] != 16:
        raise ValueError("physical recovery")
    rows = physical["rows"]
    return dict(
        trial=i,
        operations=d,
        bxor=c,
        gates=gates,
        eq74=replay["eq74"],
        eq75=replay["eq75"],
        table1=physical["table1"],
        eq73=physical["eq73"],
        max_leakage=max(r["leakage"] for r in rows),
        max_residual=max(r["table1"] for r in rows),
    )


def evaluate(data):
    if len(data) != BLOCKS * len(BATCHES):
        raise ValueError("incomplete archive")
    results = []
    for batch, (seed, n, limit) in enumerate(BATCHES):
        blocks = data[BLOCKS * batch : BLOCKS * (batch + 1)]
        histogram = Counter()
        witnesses = set()
        for k, b in enumerate(blocks):
            if (b["seed"], b["start"], b["trials"], b["limit"], b["cpp_sha256"]) != (
                seed,
                k * (n // BLOCKS),
                n // BLOCKS,
                limit,
                hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            ):
                raise ValueError("invalid archive")
            for d, c, count, i in b["short"]:
                if not (
                    0 < c <= d <= 16
                    and b["start"] <= i < b["start"] + b["trials"]
                    and count > 0
                ):
                    raise ValueError("invalid short hit")
                histogram[d, c] += count
                if d <= 11 and c <= 6:
                    witnesses.add((d, c, i))
            hits = sum(r[2] for r in b["short"])
            if limit:
                # For a capped run the short table is the complete histogram.
                record = dict(b, histogram=b["short"])
                check_block(record, seed, b["start"], b["trials"], limit)
                expected = compact(record)
                if any(b[key] != expected[key] for key in ("histogram_sha256", "best")):
                    raise ValueError("inconsistent short archive")
            if limit and hits != b["hits"]:
                raise ValueError("bad totals")
            if not limit and b["hits"] != b["trials"]:
                raise ValueError("missing first hit")
        candidates = [tuple(v) for b in blocks for v in b["best"]]
        a = min(candidates)
        h = min(candidates, key=lambda r: (r[1], r[0], r[2]))
        witnesses.update((a, h))
        checks = [verify(seed, limit, *row) for row in sorted(witnesses)]
        results.append(
            dict(
                seed=seed,
                trials=n,
                limit=limit or None,
                hits=sum(b["hits"] for b in blocks),
                steps=sum(b["steps"] for b in blocks),
                misses=n - sum(b["hits"] for b in blocks),
                operations_first=a,
                bxor_first=h,
                match_paper=histogram[11, 6],
                no_worse=sum(
                    v for (d, c), v in histogram.items() if d <= 11 and c <= 6
                ),
                short_counts=[[d, c, v] for (d, c), v in sorted(histogram.items())],
                verified_block_representatives=checks,
            )
        )
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--simulate", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    out = args.output
    out.parent.mkdir(exist_ok=True, parents=True)
    if args.simulate:
        simulate(args.simulate, args.workers)
        data = archive(args.simulate)
        out.with_name("blocks.json").write_text(
            json.dumps(data, separators=(",", ":")) + "\n"
        )
    else:
        data = json.loads((HERE / "blocks.json").read_text())
    res = evaluate(data)
    out.write_text(
        json.dumps(
            dict(
                paper="quant-ph/9604024v2 §6.3",
                paper_reproduced=False,
                paper_pair=[11, 6],
                batches=res,
            ),
            indent=2,
        )
        + "\n"
    )
    with out.with_name("comparison.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "seed",
                "limit",
                "selection",
                "trials",
                "hits",
                "trial",
                "operations",
                "bxor",
                "operations_minus_11",
                "bxor_minus_6",
                "table1",
                "eq73",
                "max_leakage",
                "max_residual",
            ]
        )
        for batch in res:
            for row in batch["verified_block_representatives"]:
                d, c, i = row["operations"], row["bxor"], row["trial"]
                tags = [
                    k
                    for k in ("operations_first", "bxor_first")
                    if batch[k] == (d, c, i)
                ]
                w.writerow(
                    [
                        batch["seed"],
                        batch["limit"],
                        "+".join(tags) or "block_representative",
                        batch["trials"],
                        batch["hits"],
                        i,
                        d,
                        c,
                        d - 11,
                        c - 6,
                        row["table1"],
                        row["eq73"],
                        row["max_leakage"],
                        row["max_residual"],
                    ]
                )


if __name__ == "__main__":
    main()
