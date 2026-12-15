"""Collect the five BB72 multi-chunk histograms with the locked author decoder."""
import argparse
import csv
import hashlib
import json
import multiprocessing as mp
from pathlib import Path
import subprocess
import sys

import numpy as np

from graphqec_neighbor import COMMIT, SHA

CHUNK = 10000
BATCH = 25
RANKS = 8
SEED = 424242


def decoder_for(upstream, p):
    sys.path.insert(0, str(upstream.resolve()))
    import stim
    import ldpc
    from graphqec.qecc import get_code
    from graphqec.decoder.bposd import BPOSD
    if (stim.__version__, ldpc.__version__, np.__version__) != ("1.15.0", "2.3.6", "1.26.4"):
        raise RuntimeError("Use Stim 1.15.0, ldpc 2.3.6 and NumPy 1.26.4")
    code = get_code("ETHBBCode", profile_name="[[72,12,6]]", check_basis="Z")
    dem = code.get_dem(5, physical_error_rate=p)
    return dem, BPOSD(dem, max_iter=3000, osd_order=10, n_process=1)


def predict(decoder, syndrome):
    """Run upstream jobs in rank order without a second layer of process pools."""
    from graphqec.decoder.bposd import _process_batch
    width = syndrome.shape[1]
    args = (decoder.detector_graphs[width], decoder.priors[width],
            decoder.max_iter, decoder.osd_order, decoder.n_omp_threads)
    batches = np.array_split(syndrome, len(syndrome) // BATCH)
    errors = np.concatenate([_process_batch((*args, b))[0] for b in batches]).astype(np.int8)
    return ((errors @ decoder.obs_graphs[width].T) % 2).astype(bool)


def check_decoder(upstream):
    dem, decoder = decoder_for(upstream, 0.003)
    s, _, _ = dem.compile_sampler(seed=SEED).sample(CHUNK)
    try:
        ref = decoder.decode(s[:250], batch_size=BATCH)
    finally:
        if decoder._pool is not None:
            decoder._pool.close()
            decoder._pool.join()
    np.testing.assert_array_equal(predict(decoder, s[:250]), ref)
    print("Direct batches equal BPOSD.decode on 250 x 12 predictions", flush=True)


def collect(job):
    upstream, cache, p, count, rank = job
    dem, decoder = decoder_for(upstream, p)
    seed = SEED + rank
    sampler = dem.compile_sampler(seed=seed)
    rows = []
    for index in range(count):
        # On resumption advance the very same RNG, never reseed per chunk.
        syndrome, obs, _ = sampler.sample(CHUNK)
        digest = hashlib.sha256(syndrome.tobytes() + obs.tobytes()).hexdigest()
        key = dict(p=p, rank=rank, seed=seed, index=index)
        path = cache / f"{p:.4f}-{rank}-{index}.json"
        if path.exists():
            entry = json.loads(path.read_text())
            if entry["sha256"] != digest or entry["key"] != key:
                raise ValueError(f"stale cache entry {path.name}")
            hist = entry["hist"]
        else:
            predicted = predict(decoder, syndrome)
            if predicted.shape != obs.shape or obs.shape != (CHUNK, 12):
                raise ValueError("unexpected logical observable shape")
            hist = np.bincount((predicted != obs).sum(axis=1), minlength=13).tolist()
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(key=key, sha256=digest, hist=hist)))
            tmp.replace(path)
            print(f"p={p} rank={rank} chunk={index+1}/{count} failed={CHUNK-hist[0]}", flush=True)
        rows.append(dict(**key, wrong_bits_histogram=hist))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("upstream", "author-csv", "cache", "output"):
        parser.add_argument("--"+opt, type=Path, required=True)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    git = ["git", "-C", str(args.upstream)]
    if (subprocess.check_output(git+["rev-parse", "HEAD"], text=True).strip() != COMMIT
            or subprocess.check_output(git+["status", "--porcelain", "-uno"])
            or hashlib.sha256(args.author_csv.read_bytes()).hexdigest() != SHA):
        raise ValueError("expected clean upstream and original benchmark table")
    with args.author_csv.open() as stream:
        budgets = {float(r["p"]): int(r["sampled shots"]) for r in csv.DictReader(stream)
                   if r["profile"] == "[[72,12,6]]" and r["decoder"] == "BPOSD"
                   and int(r["rmax"]) == 5 and float(r["p"]) <= .003}
    if len(budgets) != 5 or sum(budgets.values()) != 10890000:
        raise ValueError("unexpected budgets")
    check_decoder(args.upstream)
    block = CHUNK * RANKS
    args.cache.mkdir(parents=True, exist_ok=True)
    jobs = [(args.upstream, args.cache, p, (n + block - 1) // block, rank)
            for p, n in sorted(budgets.items(), reverse=True) for rank in range(RANKS)]
    with mp.get_context("spawn").Pool(args.workers) as pool:
        rows = [row for group in pool.map(collect, jobs, chunksize=1) for row in group]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"chunks": rows}, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
