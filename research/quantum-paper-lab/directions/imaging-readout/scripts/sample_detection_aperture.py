"""Rebuild the 50% frames, independently checking each image before fitting."""

import argparse
import csv
import hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve
from skimage.restoration import wiener

from atom_detection import disk_kernel
from author_detection import make_simulator, positions, seeded_frame, WeightedPSFFit
from sample_detection_half import CONFIG

BASE = Path(__file__).resolve().parents[1] / "results/detection-half-20261216"


def batch(args):
    config, cache, ms, rows = args
    sim = make_simulator(config, ms, fill=0.50)
    y, x = positions()
    yi, xi = y.astype(int), x.astype(int)
    p = sim.get_psf(81)
    p = p / p.sum()
    fit = WeightedPSFFit(p, (1024, 1024), y, x)
    disk = disk_kernel(2)
    for row in rows:
        i = int(row["frame"])
        digest = row["sha256"]
        dest = cache / f"{ms}-{i}.npz"
        if dest.exists():
            with np.load(dest) as z:
                if str(z["sha256"]) != digest or z["scores"].shape != (4, 1600):
                    raise ValueError(dest)
            continue
        img, truth = seeded_frame(sim, int(row["seed"]))
        if hashlib.sha256(img.tobytes()).hexdigest() != digest or truth.sum() != int(
            row["occupied"]
        ):
            raise ValueError(f"frame mismatch {ms=} {i=}")
        gn, trace = fit.fit(img, variance="paper")
        scores = np.stack(
            [
                gn,
                fftconvolve(img, disk, mode="same")[yi, xi],
                *[wiener(img, p, balance=k, clip=False)[yi, xi] for k in (3, 35)],
            ]
        )
        if not np.isfinite(scores).all():
            raise ValueError("nonfinite score")
        tmp = dest.with_suffix(".partial.npz")
        np.savez(
            tmp,
            scores=scores,
            labels=truth.ravel(),
            iterations=len(trace),
            sha256=digest,
        )
        tmp.replace(dest)
    return ms, rows[0]["frame"], rows[-1]["frame"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    if hashlib.sha256(args.config.read_bytes()).hexdigest() != CONFIG:
        raise ValueError("different camera")
    with (BASE / "frames.csv").open() as f:
        rows = list(csv.DictReader(f))
    args.cache.mkdir(parents=True, exist_ok=True)
    name = args.cache / "sampler.sha256"
    h = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if name.exists() and name.read_text() != h:
        raise ValueError("different sampler")
    name.write_text(h)
    jobs = [
        (args.config, args.cache, int(rows[j]["ms"]), rows[j : j + 30])
        for j in range(0, len(rows), 30)
    ]
    with ProcessPoolExecutor(args.workers) as pool:
        for done in pool.map(batch, jobs):
            print(*done, flush=True)


if __name__ == "__main__":
    main()
