"""Frozen Table 1 color-code network inference in restartable contiguous blocks."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import torch

from sample_graphqec_color import COMMIT, digest, install

# SHA-256 of pretrain.json and pretrain_latest/model.safetensors in Colorcode.zip
MANIFEST = {
    7: (
        120000,
        "ed2a9c711e4d943c538617fce05b0efe124ac4beb9250a8f0a1e08f342dfe597",
        "af5175f6b122f3df7edfff69ec1cf808c774698b87b3f90fcf9ffdbb633e3297",
    ),
    9: (
        160000,
        "33785506e13b26a48a452a2962ef416e6c7b6c323980d1ebcf73d3bdf99e9f02",
        "bdbc066ff3be0d4f605cf40b6e473e60a7f676e52c1136ac0fa23fa3a5fa6fbd",
    ),
    11: (
        160000,
        "42e062ed5f6b29078f951ad30af65a98895ca14efa84c0f07afdd6a260eecf9e",
        "2b856fe77bdfac420ae670acb00f6bb09e20de7c673b0bc5142ce742944d7d2d",
    ),
}


def network(code, path, d):
    from graphqec.decoder.nn import get_model
    from safetensors.torch import load_file

    config = (path / "pretrain.json").read_bytes()
    weights = path / "pretrain_latest/model.safetensors"
    if (digest(config), digest(weights.read_bytes())) != MANIFEST[d][1:]:
        raise ValueError("unexpected configuration or weights")
    cfg = json.loads(config)
    if cfg["code"] != dict(code_type="TriangleColorCode", distance=d):
        raise ValueError("unexpected color code")
    graph = code.get_tanner_graph().to(torch.device("cpu"))
    model = get_model(tanner_graph=graph, regional_compile=False, **cfg["model"])
    state = {k.removeprefix("_orig_mod."): v for k, v in load_file(weights).items()}
    for name in ("data_to_check", "data_to_logical"):
        if name in state:
            torch.testing.assert_close(
                state.pop(name),
                torch.as_tensor(getattr(graph[...], name)),
                rtol=0,
                atol=0,
            )
    model.load_state_dict(state, strict=True)
    return model.eval()


def run(d, folder, out, workers, rank):
    from graphqec.qecc import get_code

    n = (3 * d * d + 1) // 4
    code = get_code(
        "TriangleColorCode", profile_name=f"[[{n},1,{d}]]", check_basis="ZX"
    )
    dem = code.get_syndrome_circuit(
        d - 1, physical_error_rate=0.005
    ).detector_error_model()
    sampler = dem.compile_sampler(seed=424242)
    shots, config, weights = MANIFEST[d]
    batches = [sampler.sample(nshot)[:2] for nshot in (80000, shots - 80000)]
    s, y = (np.concatenate(parts) for parts in zip(*batches))
    if s.shape != (shots, (n - 1) * d) or y.shape != (shots, 1):
        raise ValueError("unexpected sample dimensions")
    model = network(code, folder, d)
    meta = dict(
        d=d,
        seed=424242,
        shots=shots,
        detectors=s.shape[1],
        upstream=COMMIT,
        config=config,
        checkpoint=weights,
        parameters=sum(p.numel() for p in model.parameters()),
        input_sha256=digest(s.tobytes() + y.tobytes()),
        dem_sha256=digest(str(dem).encode()),
        implementation=digest(Path(__file__).read_bytes()),
        environment={
            k: version(k)
            for k in ("numpy", "stim", "torch", "scipy", "einops", "safetensors")
        },
    )
    out.mkdir(parents=True, exist_ok=True)
    for i in range(rank, shots // 1000, workers):
        f = out / f"nn{d}-{i}.json"
        if f.exists():
            old = json.loads(f.read_text())
            if old["meta"] != meta or old["index"] != i:
                raise ValueError("cache mismatch")
            continue
        interval = slice(i * 1000, (i + 1) * 1000)
        pred = model.decode(s[interval], batch_size=50)
        if pred.shape != (1000, 1) or not np.isin(pred, [0, 1]).all():
            raise ValueError("invalid network predictions")
        if i == 0 and not np.array_equal(
            pred[:100], model.decode(s[:100], batch_size=25)
        ):
            raise ValueError("predictions changed with batch size")
        record = dict(
            meta=meta,
            index=i,
            errors=int((pred != y[interval]).sum()),
            predictions_sha256=digest(pred.tobytes()),
        )
        temp = f.with_suffix(".partial")
        temp.write_text(json.dumps(record) + "\n")
        temp.replace(f)
        print(d, i, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--folder", type=Path, required=True)
    p.add_argument("--distance", type=int, choices=MANIFEST, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--rank", type=int, default=0)
    args = p.parse_args()
    if not 0 <= args.rank < args.workers:
        p.error("rank out of range")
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
    torch.set_num_threads(1)
    with torch.inference_mode():
        run(args.distance, args.folder, args.output, args.workers, args.rank)


if __name__ == "__main__":
    main()
