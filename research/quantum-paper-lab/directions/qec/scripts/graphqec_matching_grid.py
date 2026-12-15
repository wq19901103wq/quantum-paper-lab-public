"""Compare the original np.linspace grid to the rates written in the S1 count table."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
import numpy as np

from graphqec_d5 import GRID, HERE, DATA, estimate
from sample_graphqec_matching import COMMIT, initialize, digest


def paired(d, rate, archived):
    from graphqec.decoder.concat_matching import ConcatMatching
    from graphqec.qecc import get_code

    rounded = round(rate, 4)
    code = get_code(
        "TriangleColorCode",
        profile_name=f"[[{(3 * d * d + 1) // 4},1,{d}]]",
        check_basis="ZX",
    )
    models = [code.get_dem(d - 1, physical_error_rate=p) for p in (rounded, rate)]
    decoders = [
        ConcatMatching(
            [m],
            [code.get_check_colors(d - 1)],
            [code.get_check_basis(d - 1)],
            code.logical_basis,
        )
        for m in models
    ]
    changes = [0, 0, 0]
    counts = [0, 0]
    if int(archived["shots"]) != 80000:
        raise ValueError("unexpected budget")
    for rank in range(8):
        samples = [
            m.compile_sampler(seed=424242 + rank).sample(10000)[:2] for m in models
        ]
        outputs = []
        for j, (s, y) in enumerate(samples):
            pred = decoders[j].decode(s, batch_size=10000)
            if pred.shape != y.shape or y.shape != (10000, 1):
                raise ValueError("shape mismatch")
            counts[j] += int(np.count_nonzero(pred != y))
            outputs.append((s, y, pred))
        for j, (a, b) in enumerate(zip(*outputs)):
            changes[j] += int(np.count_nonzero(np.any(a != b, axis=1)))
    if counts[0] != int(archived["errors"]):
        raise ValueError(
            ("archive mismatch", d, rounded, counts[0], archived["errors"])
        )
    x, sx = estimate(counts[1], 80000, d)
    y, sy = estimate(int(archived["author_errors"]), 80000, d)
    return dict(
        d=d,
        p=rounded,
        linspace=rate,
        shots=80000,
        dem=[digest(str(m).encode()) for m in models],
        changed_syndromes=changes[0],
        changed_labels=changes[1],
        changed_predictions=changes[2],
        rounded_errors=counts[0],
        linspace_errors=counts[1],
        author_errors=int(archived["author_errors"]),
        delta=x - y,
        limit=3 * (sx * sx + sy * sy) ** 0.5,
    )


def check(src, d):
    if subprocess.check_output(
        ["git", "-C", src, "rev-parse", "HEAD"], text=True
    ).strip() != COMMIT or subprocess.check_output(
        [
            "git",
            "-C",
            src,
            "status",
            "--porcelain",
            "--",
            "graphqec",
            "configs/benchmark/concat_matching_acc",
        ]
    ):
        raise ValueError("expected clean archived source")
    cfg = json.loads(
        (src / f"configs/benchmark/concat_matching_acc/TCd{d}.json").read_text()
    )
    pgrid = np.linspace(*cfg["dataset"]["error_range"]).tolist()
    if (
        [round(p, 4) for p in pgrid] != GRID
        or cfg["dataset"]["seed"] != 424242
        or cfg["distributed"]["ntasks_per_node"] != 8
        or cfg["metrics"]["chunk_size"] != 10000
    ):
        raise ValueError("unexpected sampling settings")
    initialize(src)
    with ((DATA if d == 3 else HERE) / "comparison.csv").open() as f:
        rows = {
            float(r["p"]): r
            for r in csv.DictReader(f)
            if int(r.get("d", 3)) == d and r["method"] == "ConcatMatching"
        }
    return [paired(d, v, rows[r]) for r, v in zip(GRID, pgrid) if r != v]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--distance", type=int, choices=(3, 5, 7, 9, 11), required=True)
    parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    a.output.parent.mkdir(exist_ok=True, parents=True)
    a.output.write_text(
        json.dumps(check(a.upstream.resolve(), a.distance), indent=2, allow_nan=False)
        + "\n"
    )
