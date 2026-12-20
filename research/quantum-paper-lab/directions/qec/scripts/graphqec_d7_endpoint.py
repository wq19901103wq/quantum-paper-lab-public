"""Replay the rightmost d=7 GraphQEC marker in Fig. S1 (arXiv:2502.19971v2)."""
import argparse
import csv
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from pathlib import Path

from graphqec_d5_nn_grid import COMMIT, INITIAL_SHA, UPDATED_SHA, digest, estimate, verdict

P, N, BLOCK, SEED = 0.0075, 80000, 1000, 424242
BASE = Path(__file__).resolve().parents[1] / "results/graphqec-d5-20261216/comparison.csv"


def reference(path, updated):
    if digest(path.read_bytes()) != (UPDATED_SHA if updated else INITIAL_SHA):
        raise ValueError("wrong reference file")
    p, n, k = (("physical_error_rate", "total_sampled_shots", "failed_logical_qubits")
               if updated else ("p", "sampled shots", "failed qubits"))
    with path.open() as f:
        [(line, row)] = [(i, r) for i, r in enumerate(csv.DictReader(f), 2)
                         if r["profile"] == "[[37,1,7]]" and r["decoder"] == "GraphQEC"
                         and float(r[p]) == P and int(r["rmax"]) == 6]
    return dict(line=line, errors=int(row[k]), shots=int(row[n]))


def infer(params):
    rank, workers, upstream, folder, out = params
    import numpy as np
    import torch
    from sample_graphqec_large import MANIFEST, network, install

    sys.path.insert(0, str(upstream.resolve()))
    install()
    from graphqec.qecc import get_code
    torch.set_num_threads(1)
    with torch.inference_mode():
        code = get_code("TriangleColorCode", profile_name="[[37,1,7]]", check_basis="ZX")
        dem = code.get_syndrome_circuit(6, physical_error_rate=P).detector_error_model()
        s, y = dem.compile_sampler(seed=SEED).sample(N)[:2]
        if s.shape != (N, 252) or y.shape != (N, 1):
            raise ValueError("unexpected syndrome/label dimensions")
        model = network(code, folder, 7)
        meta = dict(p=P, seed=SEED, shots=N, input_sha256=digest(s.tobytes()+y.tobytes()),
                    dem_sha256=digest(str(dem).encode()), upstream=COMMIT,
                    config=MANIFEST[7][1], checkpoint=MANIFEST[7][2],
                    parameters=sum(p.numel() for p in model.parameters()),
                    environment={k: version(k) for k in
                                 ("numpy", "stim", "torch", "scipy", "einops", "safetensors")})
        records = []
        for i in range(rank, N//BLOCK, workers):
            ix = slice(i*BLOCK, (i+1)*BLOCK)
            pred = model.decode(s[ix], batch_size=50)
            if pred.shape != (BLOCK, 1) or not np.isin(pred, [0, 1]).all():
                raise ValueError("invalid predictions")
            if i == 0 and not np.array_equal(pred[:100], model.decode(s[:100], batch_size=25)):
                raise ValueError("batch-dependent predictions")
            records.append(dict(index=i, errors=int((pred != y[ix]).sum()),
                                predictions_sha256=digest(pred.tobytes())))
            print("block", i, flush=True)
        return meta, records


def combine(parts):
    meta = parts[0][0]
    if any(m != meta for m, _ in parts):
        raise ValueError("different input or model across workers")
    rows = sorted((r for _, blocks in parts for r in blocks), key=lambda r: r["index"])
    if ([r["index"] for r in rows] != list(range(N//BLOCK))
            or any(not 0 <= r["errors"] <= BLOCK for r in rows)):
        raise ValueError("incomplete or duplicate blocks")
    return dict(meta=meta, blocks=rows)


def compare(errors, refs):
    with BASE.open() as f:
        [base] = [r for r in csv.reader(f) if r[:3] == ["7", str(P), "ConcatMatching"]]
    matching = estimate(int(base[6]), int(base[3]), 7)[0]
    results = {key: {**ref, **verdict(errors, N, ref["errors"], ref["shots"], 7)}
               for key, ref in refs.items()}
    return dict(errors=errors, shots=N, comparisons=results, matching=matching,
                below_matching=results["initial"]["local"] < matching, paper_reproduced=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("upstream", "folder", "initial", "updated", "output"):
        p.add_argument("--"+name, type=Path, required=True)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    git = ["git", "-C", str(args.upstream)]
    if (subprocess.check_output(git+["rev-parse", "HEAD"], text=True).strip() != COMMIT
            or subprocess.check_output(git+["status", "--porcelain", "--", "graphqec"])):
        raise ValueError("wrong checkout")
    refs = dict(initial=reference(args.initial, False), updated=reference(args.updated, True))
    if refs["initial"]["shots"] != N or not 1 <= args.workers <= N//BLOCK:
        raise ValueError("invalid budget")
    args.output.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(args.workers) as pool:
        run = combine(list(pool.map(infer, [(i, args.workers, args.upstream, args.folder,
                                            args.output) for i in range(args.workers)])))
    results = compare(sum(r["errors"] for r in run["blocks"]), refs)
    for name, data in (("blocks", run), ("metrics", results)):
        (args.output / (name+".json")).write_text(json.dumps(data, indent=2)+"\n")
    print(results)


if __name__ == "__main__":
    main()
