"""Independent distance-five check of Table 1 with full idle noise."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import sys
import subprocess

import numpy as np
import torch
from sample_graphqec_color import COMMIT, METHODS, digest, install, decoder
from sample_graphqec_idle import fill_idles

WEIGHTS = "ffb268bd14b9c5c16ab182b5342ed5ea0ba6c2f5ac8573d6d663948e77e49b9f"


def network(zx, folder):
    from graphqec.decoder.nn import get_model
    from safetensors.torch import load_file

    path = folder / "pretrain_latest/model.safetensors"
    if digest(path.read_bytes()) != WEIGHTS:
        raise ValueError("wrong TCd5 weights")
    cfg = json.loads((folder / "pretrain.json").read_text())
    graph = zx.get_tanner_graph().to(torch.device("cpu"))
    model = get_model(tanner_graph=graph, regional_compile=False, **cfg["model"])
    weights = {k.removeprefix("_orig_mod."): v for k, v in load_file(path).items()}
    for name in ("data_to_check", "data_to_logical"):
        if name in weights:
            torch.testing.assert_close(
                weights.pop(name),
                torch.as_tensor(getattr(graph[...], name)),
                rtol=0,
                atol=0,
            )
    model.load_state_dict(weights, strict=True)
    return model.eval()


def run(method, folder):
    from graphqec.qecc import get_code

    def build(b):
        return get_code("TriangleColorCode", profile_name="[[19,1,5]]", check_basis=b)

    zx = build("ZX")
    full = zx.get_syndrome_circuit(4, physical_error_rate=0.005)
    z = build("Z").get_syndrome_circuit(4, physical_error_rate=0.005)
    fixed, missing = fill_idles(z)
    projected = full.flattened()[:0]
    i = 0
    for op in full.flattened():
        if op.name == "DETECTOR":
            i += 1
            if 9 < i <= 81 and (i - 10) % 18 >= 9:
                continue
        projected.append(op)
    # Python sets may list the same idle qubits in a different order.
    canonical, absent = fill_idles(projected)
    if absent or canonical != fixed or i != 90:
        raise ValueError("Z projection changed the physical circuit")
    bp = method == "BPOSD"
    nn = method == "GraphQEC"
    dem = (fixed if bp else full).detector_error_model()
    if nn:
        s, y = dem.compile_sampler(seed=424242).sample(80000)[:2]
    else:
        pairs = [
            dem.compile_sampler(seed=424242 + j).sample(10000)[:2] for j in range(8)
        ]
        s, y = [np.concatenate(parts) for parts in zip(*pairs)]
    model = network(zx, folder) if nn else None
    if method == "ConcatMatching":
        from graphqec.decoder.concat_matching import ConcatMatching

        cm = ConcatMatching(
            [dem], [zx.get_check_colors(4)], [zx.get_check_basis(4)], zx.logical_basis
        )

        def predict(x):
            return cm.decode(x, batch_size=10000)
    else:
        predict = decoder(method, zx, dem, model)
    unique, inverse = np.unique(s, axis=0, return_inverse=True)
    print(method, s.shape, len(unique), flush=True)
    predictions = []
    for start in range(0, len(unique), 1000):
        predictions.append(predict(unique[start : start + 1000]))
        if start % 5000 == 0:
            print(method, start, flush=True)
    pred = np.concatenate(predictions)[inverse]
    if pred.shape != (80000, 1) or not np.array_equal(pred[:1000], predict(s[:1000])):
        raise ValueError("unexpected predictions")
    return dict(
        method=method,
        shots=len(s),
        errors=int((pred != y).sum()),
        distinct=len(unique),
        detectors=s.shape[1],
        parameters=sum(x.numel() for x in model.parameters()) if nn else 0,
        missing=missing if bp else {},
        dem_sha256=digest(str(dem).encode()),
        input_sha256=digest(s.tobytes() + y.tobytes()),
        predictions_sha256=digest(pred.tobytes()),
        checkpoint=WEIGHTS if nn else None,
        upstream=COMMIT,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--folder", type=Path, required=True)
    p.add_argument("--method", choices=METHODS, required=True)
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
    torch.set_num_threads(3)
    env = {
        k: version(k)
        for k in (
            "torch",
            "numpy",
            "stim",
            "ldpc",
            "pymatching",
            "scipy",
            "einops",
            "safetensors",
        )
    }
    with torch.inference_mode():
        record = run(args.method, args.folder)
    record["environment"] = env
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
