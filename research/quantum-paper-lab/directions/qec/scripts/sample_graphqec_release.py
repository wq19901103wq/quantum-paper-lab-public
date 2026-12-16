"""Compare BB circuits at two revisions and replay the initial BB72 stopping rule."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from importlib.metadata import version

import numpy as np

from sample_graphqec_color import COMMIT, decoder, digest, install

RELEASE = "93466f4a79ae7596a570ddb54bd7947a0ed9f09b"


def stopping(root, dem):
    cfg = json.loads((root / "configs/benchmark/bposd_acc/BB72.json").read_text())
    k = cfg["distributed"]["ntasks_per_node"]
    size = cfg["metrics"]["chunk_size"] // k
    limit = cfg["metrics"]["num_fails_required"] // k
    if (k, size, limit, cfg["dataset"]["seed"]) != (8, 1250, 125, 424242):
        raise ValueError("wrong BB72 budget")
    predict = decoder("BPOSD", None, dem, None)
    rows = []
    for rank in range(k):
        sampler = dem.compile_sampler(seed=424242 + rank)
        counts = np.zeros(13, dtype=np.int64)
        for _ in range(64):
            s, y, _ = sampler.sample(size)
            pred = predict(s)
            if y.shape != pred.shape or y.shape != (size, 12):
                raise ValueError("unexpected shape")
            counts += np.bincount((pred != y).sum(axis=1), minlength=13)
            if counts @ np.arange(13) >= limit:
                break
        else:
            raise RuntimeError("stopping limit not reached")
        rows.append(counts.tolist())
    return rows


def circuits(root, revision):
    from graphqec.qecc import get_code

    result = {
        "revision": revision,
        "environment": {k: version(k) for k in ("stim", "ldpc", "numpy", "scipy")},
        "circuits": {},
    }
    for n, d in [(72, 6), (144, 12)]:
        for basis in ("Z", "ZX"):
            code = get_code(
                "ETHBBCode", profile_name=f"[[{n},12,{d}]]", check_basis=basis
            )
            c = code.get_syndrome_circuit(d - 1, physical_error_rate=0.005)
            dem = code.get_dem(d - 1, physical_error_rate=0.005)
            ops = c.flattened()[:0]
            for op in c.flattened():
                if op.name != "DETECTOR":
                    ops.append(op)
            result["circuits"][str(n) + basis] = {
                "circuit": digest(str(c).encode()),
                "physical": digest(str(ops).encode()),
                "dem": digest(str(dem).encode()),
                "detectors": dem.num_detectors,
            }
            if n == 72 and basis == "Z" and revision == RELEASE:
                result["stopping"] = stopping(root, dem)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--revision", choices=(COMMIT, RELEASE), required=True)
    args = p.parse_args()
    root = args.upstream.resolve()
    # May be a git archive, not a checkout. Pin the input with the archive id
    # in the documented export command.
    if (root / ".git").exists():
        git = ["git", "-C", str(root)]
        if subprocess.check_output(
            git + ["rev-parse", "HEAD"], text=True
        ).strip() != args.revision or subprocess.check_output(
            git + ["status", "--porcelain", "--", "graphqec", "configs"]
        ):
            raise ValueError("wrong upstream revision")
    sys.path.insert(0, str(root))
    install()
    result = circuits(root, args.revision)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
