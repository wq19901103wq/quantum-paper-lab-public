"""Add 320,000 independent BB72 BP-OSD shots to the locked 80,000-shot run.

Keeps the locked configuration (commit 51c4074, Z checks, p=0.005, rmax=5,
min-sum max_iter=3000, OSD-CS order 10) and uses new rank seeds 424250..424281.
Compares the combined 400,000-shot estimate with the initial-submission CSV
counts (80,000 shots, 6,116 failed blocks, 37,034 wrong logical bits).
"""

import argparse
import csv
import hashlib
import json
from math import hypot
from pathlib import Path
import platform
import subprocess
import sys
import time

from graphqec_band import rate_and_se, squares

ROOT = Path(__file__).resolve().parents[1]
LOCKED = ROOT / "results/graphqec-band-20261215/locked/metrics.json"
COMMIT = "51c40743d9cb83a468c4512e34752ea807f1ce21"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def combine(old_ranks, new_ranks):
    """Aggregate whole-shot histograms from locked and fresh ranks."""
    all_ranks = old_ranks + new_ranks
    total_shots = sum(10_000 for _ in all_ranks)
    hist = [0] * 13
    for r in all_ranks:
        h = r["wrong_bits_histogram"]
        if len(h) != 13 or sum(h) != 10_000:
            raise ValueError("invalid rank histogram")
        hist = [a + b for a, b in zip(hist, h)]
    wrong_bits = sum(i * h for i, h in enumerate(hist))
    failed_blocks = total_shots - hist[0]
    local, se = rate_and_se(total_shots, wrong_bits, sum(i * i * h for i, h in enumerate(hist)))
    ref_bits, ref_blocks = 37_034, 6_116
    ref_rate, ref_se_min = rate_and_se(80_000, ref_bits, squares(ref_blocks, ref_bits)[0])
    _, ref_se_max = rate_and_se(80_000, ref_bits, squares(ref_blocks, ref_bits)[1])
    delta = local - ref_rate
    narrow, wide = 3 * hypot(se, ref_se_min), 3 * hypot(se, ref_se_max)
    return dict(
        shots=total_shots,
        failed_blocks=failed_blocks,
        wrong_bits=wrong_bits,
        local_per_round=local,
        local_se=se,
        author_per_round=ref_rate,
        author_se_min=ref_se_min,
        author_se_max=ref_se_max,
        difference_vs_author=delta,
        narrow_3se=narrow,
        wide_3se=wide,
        verdict_vs_author="within" if abs(delta) < narrow else "outside" if abs(delta) > wide else "undetermined",
        printed_value=0.00665,
        printed_half_width=0.00004,
        difference_vs_printed=local - 0.00665,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--first-seed", type=int, default=424250)
    parser.add_argument("--ranks", type=int, default=32)
    args = parser.parse_args()

    upstream = args.upstream.resolve()
    git = ["git", "-C", str(upstream)]
    if subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() != COMMIT:
        raise ValueError("unexpected upstream commit")
    if subprocess.check_output(git + ["status", "--porcelain", "--", "graphqec"]):
        raise ValueError("dirty upstream graphqec package")
    sys.path.insert(0, str(upstream))
    from graphqec.qecc import get_code
    from graphqec.decoder.bposd import BPOSD
    import ldpc
    import stim
    import numpy as np

    config = json.loads((upstream / "configs/benchmark/bposd_acc/BB72.json").read_text())
    if config["decoder"] != {"name": "BPOSD", "max_iter": 3000, "osd_order": 10}:
        raise ValueError("unexpected decoder configuration")
    spec = config["code"]
    code = get_code(spec["code_type"], profile_name=spec["profile_name"], check_basis=spec["check_basis"])
    dem = code.get_dem(5, physical_error_rate=0.005)
    if dem.num_observables != 12:
        raise ValueError("expected 12 logical observables")

    old = json.loads(LOCKED.read_text())["records"][0]
    if [r["seed"] for r in old["ranks"]] != list(range(424242, 424250)):
        raise ValueError("unexpected locked rank seeds")
    if not (args.first_seed >= 424250 and args.ranks == 32):
        raise ValueError("this script is fixed to 32 fresh ranks after seed 424249")

    started = time.monotonic()
    ranks = []
    for seed in range(args.first_seed, args.first_seed + args.ranks):
        syn, obs, _ = dem.compile_sampler(seed=seed).sample(10_000)
        decoder = BPOSD(dem, max_iter=3000, osd_order=10, n_process=args.workers)
        t0 = time.perf_counter()
        try:
            pred = decoder.decode(syn, batch_size=25)
        finally:
            if decoder._pool is not None:
                decoder._pool.close()
                decoder._pool.join()
        if pred.shape != obs.shape:
            raise ValueError("shape mismatch")
        hist = np.bincount((pred != obs).sum(axis=1), minlength=13)
        ranks.append(dict(
            seed=seed,
            shots=10_000,
            wrong_bits_histogram=hist.tolist(),
            syndrome_sha256=sha(syn.tobytes()),
            observables_sha256=sha(obs.tobytes()),
            decode_wall_seconds=time.perf_counter() - t0,
        ))
        print(f"seed={seed} failed_blocks={10000 - int(hist[0])}", flush=True)

    comparison = combine(old["ranks"], ranks)
    extra_hist = np.sum([r["wrong_bits_histogram"] for r in ranks], axis=0)
    extra_bits = int(extra_hist @ np.arange(13))
    extra_blocks = 320_000 - int(extra_hist[0])
    extra_rate, extra_se = rate_and_se(320_000, extra_bits, int(sum(i * i * h for i, h in enumerate(extra_hist))))
    comparison["extra_320k"] = dict(shots=320_000, failed_blocks=extra_blocks, wrong_bits=extra_bits,
                                    local_per_round=extra_rate, local_se=extra_se,
                                    difference_vs_author=extra_rate - comparison["author_per_round"])
    args.output.mkdir(parents=True, exist_ok=True)
    metrics = dict(
        paper_reproduced=False,
        scope="BB72 BP-OSD Table 1 row at p=0.005, 80k locked + 320k fresh shots",
        versions=dict(python=platform.python_version(), stim=stim.__version__, ldpc=ldpc.__version__, numpy=np.__version__),
        config=config,
        dem_sha256=sha(str(dem).encode()),
        locked_source="results/graphqec-band-20261215/locked/metrics.json",
        elapsed_seconds=time.monotonic() - started,
        ranks=ranks,
        comparison=comparison,
    )
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    with (args.output / "comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(comparison))
        w.writeheader()
        w.writerow(comparison)
    print(json.dumps(comparison, indent=2), flush=True)


if __name__ == "__main__":
    main()
