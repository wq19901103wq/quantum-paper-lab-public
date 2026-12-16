"""Generate BB144 Z-basis BP-OSD counts for the original Table 1 budget."""

import argparse
import json
from importlib.metadata import version
from pathlib import Path
import subprocess
import sys

import numpy as np

from sample_graphqec_color import COMMIT, decoder, digest, install


def run(rank, out):
    from graphqec.qecc import get_code

    code = get_code("ETHBBCode", profile_name="[[144,12,12]]", check_basis="Z")
    dem = code.get_dem(11, physical_error_rate=0.005)
    s, y, _ = dem.compile_sampler(seed=424242 + rank).sample(10000)
    if s.shape != (10000, 936) or y.shape != (10000, 12):
        raise ValueError((s.shape, y.shape))
    decode = decoder("BPOSD", None, dem, None)
    meta = dict(
        upstream=COMMIT,
        seed=424242 + rank,
        shots=10000,
        detectors=s.shape[1],
        observables=12,
        max_iter=3000,
        osd_order=10,
        dem_sha256=digest(str(dem).encode()),
        input_sha256=digest(s.tobytes() + y.tobytes()),
        implementation=digest(Path(__file__).read_bytes()),
        backend=digest(
            Path(__file__).with_name("sample_graphqec_color.py").read_bytes()
        ),
        environment={k: version(k) for k in ("numpy", "scipy", "ldpc", "stim")},
    )
    out.mkdir(parents=True, exist_ok=True)
    for i in range(10):
        block = 10 * rank + i
        f = out / f"bb144-{block}.json"
        if f.exists():
            old = json.loads(f.read_text())
            if old["meta"] != meta or old["index"] != block:
                raise ValueError("incompatible block")
            continue
        start = i * 1000
        pred = np.concatenate([decode(s[k : k + 500]) for k in (start, start + 500)])
        if pred.shape != (1000, 12) or not np.isin(pred, [0, 1]).all():
            raise ValueError("invalid prediction")
        h = np.bincount((pred != y[start : start + 1000]).sum(axis=1), minlength=13)
        tmp = f.with_suffix(".partial")
        tmp.write_text(
            json.dumps(
                dict(
                    meta=meta,
                    index=block,
                    histogram=h.tolist(),
                    predictions_sha256=digest(pred.tobytes()),
                )
            )
            + "\n"
        )
        tmp.replace(f)
        print(block, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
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
        raise ValueError("wrong checkout")
    sys.path.insert(0, str(root))
    install()
    run(args.rank, args.output)


if __name__ == "__main__":
    main()
