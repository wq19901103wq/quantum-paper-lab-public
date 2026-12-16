"""Replay the last three Table 1 color-code BP-OSD cells, one fixed stream per rank."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

from sample_graphqec_color import COMMIT, decoder, digest, install
from sample_graphqec_idle import fill_idles


def corrected(d):
    from graphqec.qecc import get_code

    n = (3 * d * d + 1) // 4
    m = (n - 1) // 2

    def build(basis):
        code = get_code(
            "TriangleColorCode", profile_name=f"[[{n},1,{d}]]", check_basis=basis
        )
        return code.get_syndrome_circuit(d - 1, physical_error_rate=0.005)

    raw = build("Z")
    full = build("ZX").flattened()
    fixed, missing = fill_idles(raw)
    projected = full[:0]
    i = 0
    for op in full:
        if op.name == "DETECTOR":
            i += 1
            if m < i <= m + 2 * m * (d - 1) and (i - 1 - m) % (2 * m) >= m:
                continue
        projected.append(op)
    canonical, extra = fill_idles(projected)
    if (
        extra
        or canonical != fixed
        or i != 2 * m * d
        or fixed.num_detectors != m * (d + 1)
        or fixed.num_qubits != 2 * n - 1
        or fixed.num_observables != 1
        or not missing
    ):
        raise ValueError("unexpected projected circuit")
    return fixed.detector_error_model(), missing


def run(d, rank):
    dem, missing = corrected(d)
    s, y = dem.compile_sampler(seed=424242 + rank).sample(10000)[:2]
    decode = decoder("BPOSD", None, dem, None)
    predictions = []
    for start in range(0, len(s), 500):
        pred = decode(s[start : start + 500])
        predictions.append(pred)
        print(d, rank, start + len(pred), flush=True)
    out = np.concatenate(predictions)
    if y.shape != out.shape or y.shape != (10000, 1):
        raise ValueError("unexpected truth or prediction dimensions")
    return dict(
        d=d,
        rank=rank,
        seed=424242 + rank,
        shots=len(s),
        errors=int((out != y).sum()),
        detectors=s.shape[1],
        missing=missing,
        dem_sha256=digest(str(dem).encode()),
        input_sha256=digest(s.tobytes() + y.tobytes()),
        predictions_sha256=digest(out.tobytes()),
        upstream=COMMIT,
        environment={
            k: version(k) for k in ("numpy", "stim", "ldpc", "torch", "scipy")
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--distance", type=int, choices=(7, 9, 11), required=True)
    p.add_argument("--rank", type=int, choices=range(8), required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    root = args.upstream.resolve()
    git = ["git", "-C", str(root)]
    if subprocess.check_output(
        git + ["rev-parse", "HEAD"], text=True
    ).strip() != COMMIT or subprocess.check_output(
        git + ["status", "--porcelain", "--", "graphqec"]
    ):
        raise ValueError("expected original repository version")
    sys.path.insert(0, str(root))
    install()
    result = run(args.distance, args.rank)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
