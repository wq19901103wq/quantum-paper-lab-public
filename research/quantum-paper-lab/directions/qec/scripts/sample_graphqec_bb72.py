"""Decode one fixed BB72 release-sized sample. Only prediction is partitioned."""

import argparse
import json
from importlib.metadata import version
from pathlib import Path
import subprocess
import sys

import numpy as np
import torch

from sample_graphqec_color import COMMIT, digest, install

CONFIG = "823c68c28c3df8c0c16193014e3addf05b6ded311f8f5e9cb4bcf9fcd5fef894"
MODEL = "b5b5bb3f64fb9d07887a3c29bef182794f745b77d1f268db80eaf3296445f149"


def network(code, config, checkpoint):
    from graphqec.decoder.nn import get_model
    from safetensors.torch import load_file

    if digest(config) != CONFIG or digest(checkpoint.read_bytes()) != MODEL:
        raise ValueError("unexpected configuration or checkpoint")
    decoder = json.loads(config)["decoder"]
    decoder.pop("chkpt")
    graph = code.get_tanner_graph().to(torch.device("cpu"))
    model = get_model(tanner_graph=graph, regional_compile=False, **decoder)
    state = {k.removeprefix("_orig_mod."): v for k, v in load_file(checkpoint).items()}
    for key in ("data_to_check", "data_to_logical"):
        torch.testing.assert_close(
            state.pop(key), torch.as_tensor(getattr(graph[...], key)), rtol=0, atol=0
        )
    model.load_state_dict(state, strict=True)
    return model.eval()


def run(root, checkpoint, out, workers, rank):
    from graphqec.qecc import get_code

    config = (root / "configs/benchmark/repro/BB72_acc_release.json").read_bytes()
    code = get_code("ETHBBCode", profile_name="[[72,12,6]]", check_basis="ZX")
    model = network(code, config, checkpoint)
    dem = code.get_dem(5, physical_error_rate=0.005)
    s, y, _ = dem.compile_sampler(seed=424242).sample(80000)
    if s.shape != (80000, 432) or y.shape != (80000, 12):
        raise ValueError((s.shape, y.shape))
    meta = dict(
        seed=424242,
        shots=80000,
        detectors=432,
        observables=12,
        batch_size=125,
        upstream=COMMIT,
        config=CONFIG,
        checkpoint=MODEL,
        parameters=sum(p.numel() for p in model.parameters()),
        input_sha256=digest(s.tobytes() + y.tobytes()),
        dem_sha256=digest(str(dem).encode()),
        implementation=digest(Path(__file__).read_bytes()),
        backend=digest(Path(__file__).with_name("graphqec_cpu.py").read_bytes()),
        environment={
            k: version(k)
            for k in ("numpy", "stim", "torch", "scipy", "einops", "safetensors")
        },
    )
    print(meta, flush=True)
    out.mkdir(parents=True, exist_ok=True)
    for i in range(rank, 80, workers):
        f = out / f"bb72-{i}.json"
        interval = slice(i * 1000, (i + 1) * 1000)
        if f.exists():
            old = json.loads(f.read_text())
            if old["meta"] != meta or old["index"] != i:
                raise ValueError("incompatible block")
            continue
        pred = model.decode(s[interval], batch_size=125)
        if pred.shape != (1000, 12) or not np.isin(pred, [0, 1]).all():
            raise ValueError("invalid prediction")
        if i == 0 and not np.array_equal(
            pred[:125], model.decode(s[:125], batch_size=25)
        ):
            raise ValueError("batch control failed")
        hist = np.bincount((pred != y[interval]).sum(axis=1), minlength=13)
        record = dict(
            meta=meta,
            index=i,
            histogram=hist.tolist(),
            predictions_sha256=digest(pred.tobytes()),
        )
        tmp = f.with_suffix(".partial")
        tmp.write_text(json.dumps(record) + "\n")
        tmp.replace(f)
        print(i, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--checkpoint", type=Path, required=True)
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
        run(root, args.checkpoint, args.output, args.workers, args.rank)


if __name__ == "__main__":
    main()
