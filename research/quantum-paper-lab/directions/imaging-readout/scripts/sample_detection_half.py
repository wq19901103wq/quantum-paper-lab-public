"""Recreate twelve exposure settings with the public optical simulator and 50% loading."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.signal import fftconvolve
from skimage.restoration import richardson_lucy, wiener

from atom_detection import disk_kernel
from read_detection_half import TIMES
from author_detection import (
    make_simulator,
    positions,
    seeded_frame,
    StateReconstruction,
    WeightedPSFFit,
)

CONFIG = "1891e3d4cf5c6f3012e75450de289475cfd9951969d8684c303230a2b30e9c17"
METHODS = ("roi", "wiener10", "rl2", "rl3", "rl4", "sr_npr", "gn_paper")


def batch(args):
    config, cache, ms, first, stop = args
    os.environ["LIBICS_CONFIG_DIR"] = str(cache / f"libics-{os.getpid()}")
    os.environ["NUMBA_NUM_THREADS"] = "1"
    sim = make_simulator(config, ms, fill=0.50)
    y, x = positions()
    yi, xi = y.astype(int), x.astype(int)
    disk = disk_kernel(5)
    p = sim.get_psf(41)
    p = p / p.sum()
    q = sim.get_psf(81)
    q = q / q.sum()
    fit = WeightedPSFFit(p, (1024, 1024), y, x)
    sr = StateReconstruction(p, y, x)
    for i in range(first, stop):
        seed = 20261102 + TIMES.index(ms) * 100000 + i
        dest = cache / f"{ms}-{i}.npz"
        if dest.exists():
            with np.load(dest) as saved:
                if int(saved["seed"]) != seed or saved["scores"].shape != (7, 1600):
                    raise ValueError(dest)
            continue
        img, truth = seeded_frame(sim, seed)
        values = [
            fftconvolve(img, disk, mode="same")[yi, xi],
            wiener(img, q, balance=10, clip=False)[yi, xi],
        ]
        values.extend(
            richardson_lucy(img.astype(float), q, num_iter=k, clip=False)[yi, xi]
            for k in (2, 3, 4)
        )
        values.append(sr.scores(img.astype(float) - 200.0))
        gn, trace = fit.fit(img, variance="paper")
        values.append(gn)
        scores = np.stack(values)
        if scores.shape != (7, 1600) or not np.isfinite(scores).all():
            raise ValueError("invalid scores")
        tmp = dest.with_suffix(".partial.npz")
        np.savez(
            tmp,
            seed=seed,
            sha256=hashlib.sha256(img.tobytes()).hexdigest(),
            scores=scores,
            labels=truth.ravel(),
            iterations=len(trace),
        )
        tmp.replace(dest)
    return ms, first, stop


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--cache", type=Path, required=True)
    p.add_argument("--workers", type=int, default=1)
    args = p.parse_args()
    if hashlib.sha256(args.config.read_bytes()).hexdigest() != CONFIG:
        raise ValueError("unexpected camera config")
    args.cache.mkdir(parents=True, exist_ok=True)
    manifest = args.cache / "config.json"
    identity = dict(
        sha256=CONFIG,
        fill=0.5,
        methods=list(METHODS),
        script=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    )
    if manifest.exists():
        previous = json.loads(manifest.read_text())
        # The eight-exposure sampler uses ms//5 - 1, identical on the first eight.
        first_eight = dict(
            identity,
            script="3f0e51037d2add033043fa4ff7e6e8186c5b0d66dff1098b6b666825a0723ff7",
        )
        if previous != identity and (
            previous != first_eight
            or any(
                int(f.stem.split("-")[0]) not in TIMES[:8]
                for f in args.cache.glob("*.npz")
            )
        ):
            raise ValueError("different cache version")
    manifest.write_text(json.dumps(identity))
    jobs = [
        (args.config, args.cache, ms, start, start + 20)
        for start in range(0, 120, 20)
        for ms in TIMES
    ]
    with ProcessPoolExecutor(args.workers) as pool:
        for done in pool.map(batch, jobs):
            print(*done, flush=True)


if __name__ == "__main__":
    main()
