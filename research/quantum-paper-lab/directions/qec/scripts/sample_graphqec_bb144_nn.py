"""Reproduce the v2 BB144 neural row in 16 fixed, independently resumable streams."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import torch
from sample_graphqec_color import COMMIT, digest, install

CONFIG_REV = "121405599013db25a669f3c9b7f48da10484ddff"
CONFIG_SHA = "40363d583250a8cce671427d06a23ada1ee5b89fb1aa75a85eb2ddaf18dde2b3"
MODEL = "f8a9408eec3af187bf628fdf9e0555d42d16a760a2f6b46228bf19653e03c7e8"
DEM = "4a18334ce67f22d1c170fbc8de02fe8ecf089f25618f77ef5c727f0c1140496f"
N, BLOCK, BATCH = 25000, 250, 50


def load_model(root, weights):
    from graphqec.qecc import get_code
    from graphqec.decoder.nn import get_model
    from safetensors.torch import load_file

    cfg = subprocess.check_output(
        [
            "git",
            "-C",
            str(root),
            "show",
            CONFIG_REV + ":configs/benchmark/graphqec_acc/BB144_high.json",
        ]
    )
    path = weights / "pretrain_latest/model.safetensors"
    if digest(cfg) != CONFIG_SHA or digest(path.read_bytes()) != MODEL:
        raise ValueError("unexpected configuration or checkpoint")
    spec = json.loads(cfg)
    decoder = spec["decoder"]
    decoder.pop("chkpt")
    if decoder != json.loads((weights / "pretrain.json").read_text())["model"]:
        raise ValueError("release and benchmark models differ")
    code = get_code(spec["code"].pop("code_type"), **spec["code"])
    dem = code.get_dem(11, physical_error_rate=0.005)
    if digest(str(dem).encode()) != DEM:
        raise ValueError("wrong BB144 ZX detector model")
    graph = code.get_tanner_graph().to(torch.device("cpu"))
    model = get_model(tanner_graph=graph, regional_compile=False, **decoder)
    state = {k.removeprefix("_orig_mod."): v for k, v in load_file(path).items()}
    for key in ("data_to_check", "data_to_logical"):
        torch.testing.assert_close(
            state.pop(key), torch.as_tensor(getattr(graph[...], key)), atol=0, rtol=0
        )
    model.load_state_dict(state, strict=True)
    return model.eval(), dem


def predict(model, detectors, batch):
    out = model.decode(detectors, batch_size=batch, return_prob=True)
    if (
        out.shape != (len(detectors), 12)
        or not np.isfinite(out).all()
        or not ((0 <= out) & (out <= 1)).all()
    ):
        raise ValueError("invalid probability output")
    return out


def probe(model, detectors, device):
    model.to(device)
    model.tanner_graph = model.tanner_graph.to(torch.device(device))
    results = []
    for b in [BATCH, BATCH, 10]:
        start = time.perf_counter()
        p = predict(model, detectors[:BATCH], b)
        print(device, b, time.perf_counter() - start, flush=True)
        results.append(p)
    return np.stack(results)


def run(args):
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
    model, dem = load_model(root, args.weights)
    if args.probe:
        x, _, _ = dem.compile_sampler(seed=424242).sample(N)
        args.output.mkdir(parents=True, exist_ok=True)
        np.save(
            args.output / ("probe-" + args.probe + ".npy"), probe(model, x, args.probe)
        )
        return
    params = sum(p.numel() for p in model.parameters())
    streams = {}
    for rank in range(args.worker, 16, args.workers):
        x, y, _ = dem.compile_sampler(seed=424242 + rank).sample(N)
        if x.shape != (N, 1728) or y.shape != (N, 12):
            raise ValueError("wrong syndrome dimensions")
        meta = dict(
            seed=424242 + rank,
            stream=rank,
            n=N,
            batch=BATCH,
            params=params,
            checkpoint=MODEL,
            dem=DEM,
            code=COMMIT,
            config=CONFIG_SHA,
            input=digest(x.tobytes() + y.tobytes()),
            implementation=digest(Path(__file__).read_bytes()),
            backend=digest(Path(__file__).with_name("graphqec_cpu.py").read_bytes()),
            versions={
                k: version(k)
                for k in ("numpy", "stim", "torch", "scipy", "einops", "safetensors")
            },
        )
        streams[rank] = (x, y, meta)
    args.output.mkdir(parents=True, exist_ok=True)
    for block in range(args.blocks):
        sl = slice(block * BLOCK, (block + 1) * BLOCK)
        for rank, (x, y, meta) in streams.items():
            dst = args.output / f"{rank:02}-{block:02}.json"
            if dst.exists():
                old = json.loads(dst.read_text())
                if (
                    old["meta"] != meta
                    or old["block"] != block
                    or sum(old["histogram"]) != BLOCK
                ):
                    raise ValueError(f"incompatible block {dst}")
                continue
            prediction = np.rint(predict(model, x[sl], BATCH)).astype(bool)
            h = np.bincount((prediction != y[sl]).sum(axis=1), minlength=13)
            row = dict(
                meta=meta,
                block=block,
                histogram=h.tolist(),
                prediction=digest(prediction.tobytes()),
            )
            tmp = dst.with_suffix(".partial")
            tmp.write_text(json.dumps(row, allow_nan=False) + "\n")
            tmp.replace(dst)
            print(rank, block, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("upstream", "weights", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--worker", type=int, default=0)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--blocks", type=int, default=100)
    p.add_argument("--probe", choices=("cpu", "mps"))
    a = p.parse_args()
    if not 0 <= a.worker < a.workers <= 16 or not 1 <= a.blocks <= 100:
        p.error("invalid worker or block count")
    with torch.inference_mode():
        run(a)
