"""Run the released BB72 network or author BP+OSD settings on author DEMs.

CPU inference only; reduced shot budgets must not be labelled full reproduction.
The two methods use their respective released syndrome bases, not paired shots.
"""
import argparse
import hashlib
import json
import platform
import resource
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import torch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--method", choices=("nn", "bposd"), required=True)
    parser.add_argument("--rates", type=float, nargs="+", default=[.001, .003, .005, .0075])
    parser.add_argument("--shots", type=int, default=1024)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--seed", type=int, default=424242)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    torch.set_num_threads(args.threads)
    sys.path.insert(0, str(args.upstream.resolve()))
    if args.method == "nn":
        from graphqec_cpu import install
        install()
    from graphqec.qecc import get_code
    from graphqec.benchmark.utils import get_lfr
    code = get_code("ETHBBCode", profile_name="[[72,12,6]]",
                    check_basis="ZX" if args.method == "nn" else "Z")
    metadata = dict(command=sys.argv, method=args.method, cycles=5, logical_qubits=12,
                    physical_model="author ETHBBCode DEM", check_basis=code.check_basis,
                    seed=args.seed, sampling="independent DEM samples per method/rate",
                    upstream_commit=subprocess.check_output(["git", "-C", str(args.upstream), "rev-parse", "HEAD"], text=True).strip(),
                    platform=platform.platform(), python=platform.python_version(),
                    torch=torch.__version__, numpy=np.__version__,
                    scope="released model inference; not retraining or original failure-count budget",
                    paper_reproduced=False)
    if args.method == "nn":
        from safetensors.torch import load_file
        from graphqec.decoder.nn import get_model
        cfg = json.loads((args.upstream / "configs/benchmark/repro/BB72_acc_release.json").read_text())["decoder"]
        cfg.pop("chkpt")
        graph = code.get_tanner_graph().to(torch.device("cpu"))
        model = get_model(tanner_graph=graph, regional_compile=False, **cfg)
        weights = {k.replace("_orig_mod.", ""): v for k, v in load_file(args.checkpoint).items()}
        # The release also stores two static edge tables that this source version
        # reconstructs from the code. Remove only exact duplicates, never weights.
        graph_tables = {}
        for name in ("data_to_check", "data_to_logical"):
            stored = weights.pop(name)
            current = torch.as_tensor(getattr(graph[...], name))
            if stored.dtype != current.dtype or not torch.equal(stored, current):
                raise ValueError(f"Checkpoint graph differs from current code: {name}")
            graph_tables[name] = dict(shape=list(stored.shape), dtype=str(stored.dtype), exact_match=True)
        model.load_state_dict(weights, strict=True)
        model.eval()
        metadata.update(checkpoint_sha256=hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
                        parameters=sum(p.numel() for p in model.parameters()), strict_load=True,
                        redundant_static_graph_tables=graph_tables,
                        backend="FLA v0.3.0 equations in CPU PyTorch; CUDA numerical equivalence not measured")
        print(f"Strict load OK: {metadata['parameters']} parameters", flush=True)
        # Independently assert the complete syndrome/observable dimensions and noiseless output.
        # The author's DEM builder explicitly forbids p=0; its detector layout
        # is independent of p. Supply the no-fault syndrome directly.
        zero_dem = code.get_dem(5, physical_error_rate=args.rates[0])
        zero_s = np.zeros((4, zero_dem.num_detectors), dtype=bool)
        zero_o = np.zeros((4, zero_dem.num_observables), dtype=bool)
        zero_pred = model.decode(zero_s, batch_size=4)
        assert zero_pred.shape == zero_o.shape and not np.any(zero_pred != zero_o)
        metadata["noiseless_test"] = "4/4 correct"
    else:
        from graphqec.decoder.bposd import BPOSD
        metadata.update(bp_max_iter=3000, osd_order=10, n_process=1)
    (args.output / "run.json").write_text(json.dumps(metadata, indent=2))
    records = []
    for p in args.rates:
        dem = code.get_dem(5, physical_error_rate=p)
        sampler = dem.compile_sampler(seed=args.seed)
        if args.method == "bposd":
            model = BPOSD(dem, max_iter=3000, osd_order=10, n_process=1)
        errors = failed_shots = total = 0
        decode_seconds = sampling_seconds = 0.
        data_hash = hashlib.sha256()
        point_start = time.perf_counter()
        try:
            for offset in range(0, args.shots, args.batch_size):
                n = min(args.batch_size, args.shots - offset)
                t0 = time.perf_counter()
                syndromes, observables, _ = sampler.sample(n)
                sampling_seconds += time.perf_counter() - t0
                t0 = time.perf_counter()
                predictions = model.decode(syndromes, batch_size=args.batch_size)
                decode_seconds += time.perf_counter() - t0
                assert predictions.shape == observables.shape == (n, 12)
                err = predictions != observables
                errors += int(err.sum())
                failed_shots += int(err.any(axis=1).sum())
                total += n
                data_hash.update(syndromes.tobytes() + observables.tobytes())
                if total % (args.batch_size * 8) == 0 or total == args.shots:
                    print(f"{args.method} p={p:g}: {total}/{args.shots}, bit errors={errors}, block errors={failed_shots}, {time.perf_counter()-point_start:.1f}s", flush=True)
        finally:
            if args.method == "bposd" and model._pool is not None:
                model._pool.close()
                model._pool.join()
        bit_rate = errors / (total * 12)
        records.append(dict(p=p, shots=total, failed_qubits=errors, failed_shots=failed_shots,
                            logical_error_rate=bit_rate, logical_block_error_rate=failed_shots / total,
                            logical_failure_rate_per_round=float(get_lfr(bit_rate, 5)),
                            decode_seconds=decode_seconds, sampling_seconds=sampling_seconds,
                            wall_seconds=time.perf_counter()-point_start,
                            num_detectors=dem.num_detectors,
                            dem_sha256=hashlib.sha256(str(dem).encode()).hexdigest(),
                            sample_sha256=data_hash.hexdigest()))
        (args.output / "metrics.json").write_text(json.dumps(dict(records=records), indent=2))
    metadata.update(status="passed", wall_seconds=time.perf_counter()-start,
                    peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024))
    (args.output / "run.json").write_text(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
