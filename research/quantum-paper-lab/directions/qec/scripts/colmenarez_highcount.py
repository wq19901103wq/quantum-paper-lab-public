"""High-count (50M fresh shots each) check of three marginal Colmenarez points.

Covers rotated ME d=11 idx=5 and rotated UE d=3 idx=5 (logical |+>, Fig. S4)
plus unrotated UEA d=9 idx=3 (logical |0>, Fig. 5b). Reuses the author's
Zenodo 18014961 v1 circuits, non-decomposed MWPM, and the pre-agreed
tolerance 3*sqrt(h^2 + q(1-q)/N) + 0.002*q with fresh seeds.
"""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import math
from pathlib import Path
import platform
import time

from colmenarez_plus import SHA, load_circuits, tolerance
from decoder_metrics import wilson

POINTS = [
    ("X", ("rotated", "ME", 11, 5), 17, 1.3999772222885391e-06, 3.741164513540635e-07),
    ("X", ("rotated", "UE", 3, 5), 2346, 0.0004341016539804615, 6.578412578057524e-06),
    ("Z", ("unrotated", "UEA", 9, 3), 20, 1.4999160473081047e-06, 3.8735074767604796e-07),
]
BATCH = 100_000
SHOTS_PER_POINT = 50_000_000
SEED_BASE = 20_261_216_000


def sample_chunk(job):
    import pymatching
    import stim
    from colmenarez_fig5 import inspect
    from decoder_metrics import logical_error_counts

    side, key, text, seed, batches = job
    layout, scheme, d, index = key
    c = stim.Circuit(text)
    structure, p = inspect(c, index)
    sampler = c.compile_detector_sampler(seed=seed)
    decoder = pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=False))
    errors = 0
    for _ in range(batches):
        events, flips = sampler.sample(BATCH, separate_observables=True)
        errors += logical_error_counts(decoder.decode_batch(events), flips)["errors"]
    return dict(side=side, layout=layout, scheme=scheme, d=d, index=index, p=p,
                seed=seed, shots=batches * BATCH, errors=errors, **structure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()

    import hashlib
    import platform
    import numpy as np
    import pymatching
    import stim
    from colmenarez_fig5 import inspect

    x_circuits = load_circuits(args.archive, "X")
    z_circuits = load_circuits(args.archive, "Z")
    started = time.monotonic()
    jobs = []
    for n, (side, key, _, _, _) in enumerate(POINTS):
        text = (x_circuits if side == "X" else z_circuits)[key]
        inspect(stim.Circuit(text), key[-1])
        for half in range(2):
            jobs.append((side, key, text, SEED_BASE + 2 * n + half, SHOTS_PER_POINT // (2 * BATCH)))

    chunks = []
    with ProcessPoolExecutor(args.workers) as pool:
        for row in pool.map(sample_chunk, jobs):
            chunks.append(row)
            print(f"{row['side']} {row['layout']} {row['scheme']} d={row['d']} seed={row['seed']} errors={row['errors']}", flush=True)

    results = []
    for side, key, old_errors, q, h in POINTS:
        part = [c for c in chunks if (c["side"], c["layout"], c["scheme"], c["d"], c["index"]) == (side, *key)]
        new_errors = sum(c["errors"] for c in part)
        new_shots = sum(c["shots"] for c in part)
        total_shots = new_shots + 5_000_000
        total_errors = old_errors + new_errors
        pL = total_errors / total_shots
        new_pL = new_errors / new_shots
        delta = pL - q
        lim_new = tolerance(q, h, new_shots)
        lim_all = tolerance(q, h, total_shots)
        results.append(dict(
            side=side, layout=key[0], scheme=key[1], d=key[2], index=key[3], p=part[0]["p"],
            old_shots=5_000_000, old_errors=old_errors,
            new_shots=new_shots, new_errors=new_errors, new_pL=new_pL,
            new_delta=new_pL - q, new_limit=lim_new, new_outside=int(abs(new_pL - q) > lim_new),
            combined_shots=total_shots, combined_errors=total_errors, combined_pL=pL,
            combined_wilson95=wilson(total_errors, total_shots),
            figure=q, half_bar=h, delta=delta, limit=lim_all, outside=int(abs(delta) > lim_all),
        ))

    args.output.mkdir(parents=True, exist_ok=True)
    metrics = dict(
        paper_reproduced=False,
        archive_sha256=hashlib.sha256(args.archive.read_bytes()).hexdigest(),
        versions=dict(python=platform.python_version(), numpy=np.__version__, stim=stim.__version__, pymatching=pymatching.__version__),
        seed_base=SEED_BASE,
        batch=BATCH,
        elapsed_seconds=time.monotonic() - started,
        tolerance_formula="3*sqrt(h*h+q*(1-q)/N)+0.002*q",
        points=results,
    )
    (args.output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    with (args.output / "comparison.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0]))
        w.writeheader()
        w.writerows(results)
    print(json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
