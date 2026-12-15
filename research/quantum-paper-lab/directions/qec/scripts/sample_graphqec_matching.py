"""Run Concat-Matching on the S1 grids and the Table 1 subset."""

import argparse
import csv
import json
from pathlib import Path
import sys
import subprocess

import numpy as np

from sample_graphqec_color import COMMIT, INITIAL, digest, install


def simulate(d, p, shots, start=0):
    from graphqec.decoder.concat_matching import ConcatMatching
    from graphqec.qecc import get_code

    profile = f"[[{(3 * d * d + 1) // 4},1,{d}]]"
    code = get_code("TriangleColorCode", profile_name=profile, check_basis="ZX")
    dem = code.get_dem(d - 1, physical_error_rate=p)
    cm = ConcatMatching(
        [dem],
        [code.get_check_colors(d - 1)],
        [code.get_check_basis(d - 1)],
        code.logical_basis,
    )
    if shots % 10000:
        raise ValueError("incomplete block")
    failures = []
    for j in range(shots // 10000):
        s, y = dem.compile_sampler(seed=424242 + start + j).sample(10000)[:2]
        pred = cm.decode(s, batch_size=10000)
        if pred.shape != y.shape or y.shape != (10000, 1):
            raise ValueError("unexpected sample dimensions")
        failures.append(int(np.count_nonzero(pred != y)))
    return dict(
        errors=sum(failures),
        stream_errors=failures,
        dem_sha256=digest(str(dem).encode()),
    )


def initialize(root):
    sys.path.insert(0, str(root))
    install()


def extend(a, root):
    import concurrent.futures
    import multiprocessing

    jobs = []
    with a.initial.open() as f:
        for line, r in enumerate(csv.DictReader(f), 2):
            if r["decoder"] != "ConcatMatching" or r["code"] != "ColorCode":
                continue
            d, p = int(r["d"]), round(float(r["p"]), 4)
            if d not in (9, 11) or p == 0.005:
                continue
            n = int(r["sampled shots"])
            if n % 10000 or int(r["rmax"]) != d - 1:
                raise ValueError("unexpected budget")
            for start in range(0, n // 10000, 150):
                jobs.append(
                    (
                        d,
                        p,
                        start,
                        min(n // 10000 - start, 150) * 10000,
                        line,
                        n,
                        int(r["failed qubits"]),
                    )
                )
    cache = a.output.parent / "streams"
    cache.mkdir(parents=True, exist_ok=True)
    jobs.sort(key=lambda t: -(t[0] ** 2) * t[3])
    with concurrent.futures.ProcessPoolExecutor(
        a.workers,
        mp_context=multiprocessing.get_context("spawn"),
        initializer=initialize,
        initargs=(root,),
    ) as pool:
        pending = {}
        for d, p, j, shots, line, n, k in jobs:
            part = cache / f"{line}-{j}.json"
            if not part.exists():
                pending[pool.submit(simulate, d, p, shots, j)] = part
        for future in concurrent.futures.as_completed(pending):
            part = pending[future]
            part.write_text(json.dumps(future.result()))
            print(part.name, flush=True)
    out = {}
    for d, p, j, shots, line, n, k in sorted(jobs):
        entry = json.loads((cache / f"{line}-{j}.json").read_text())
        rec = out.setdefault(
            line,
            dict(
                d=d,
                p=p,
                line=line,
                shots=n,
                initial=k,
                stream_errors=[],
                dem_sha256=entry["dem_sha256"],
            ),
        )
        if (
            rec["dem_sha256"] != entry["dem_sha256"]
            or j != len(rec["stream_errors"])
            or len(entry["stream_errors"]) * 10000 != shots
            or sum(entry["stream_errors"]) != entry["errors"]
        ):
            raise ValueError("inconsistent stream")
        rec["stream_errors"].extend(entry["stream_errors"])
        rec["errors"] = sum(rec["stream_errors"])
    if len(out) != 26:
        raise ValueError("unexpected extension size")
    a.output.write_text(json.dumps(list(out.values()), indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--initial", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--distance", type=int, choices=(5, 7, 9, 11))
    mode.add_argument("--extend", action="store_true")
    a = parser.parse_args()
    root = a.upstream.resolve()
    git = ["git", "-C", str(root)]
    if (
        subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
        != COMMIT
        or subprocess.check_output(git + ["status", "--porcelain", "--", "graphqec"])
        or digest(a.initial.read_bytes()) != INITIAL
    ):
        raise ValueError("unexpected checkout or counts")
    if a.extend:
        return extend(a, root)
    initialize(root)
    d = a.distance
    results = []
    with a.initial.open() as f:
        for line, r in enumerate(csv.DictReader(f), 2):
            if (
                r["decoder"] != "ConcatMatching"
                or int(r["d"]) != d
                or r["code"] != "ColorCode"
            ):
                continue
            p = round(float(r["p"]), 4)
            if d > 7 and p != 0.005:
                continue
            n = int(r["sampled shots"])
            if int(r["rmax"]) != d - 1:
                raise ValueError("unexpected cycle count")
            data = {} if (d, p) == (5, 0.005) else simulate(d, p, n)
            results.append(
                dict(
                    d=d,
                    p=p,
                    line=line,
                    shots=n,
                    initial=int(r["failed qubits"]),
                    **data,
                )
            )
            print(d, p, n, data.get("errors", "reuse"), flush=True)
    if len(results) != (14 if d < 9 else 1):
        raise ValueError("incomplete table")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
