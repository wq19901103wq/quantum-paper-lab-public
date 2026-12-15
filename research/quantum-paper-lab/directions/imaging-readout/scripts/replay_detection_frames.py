"""Regenerate the original 20 calibration and 100 held-out images per exposure, checking every hash."""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve
from skimage.restoration import wiener

from atom_detection import disk_kernel
from author_detection import make_simulator, seeded_frame, positions, WeightedPSFFit
from detection_variance import EXPOSURES_MS

RESULTS = Path(__file__).resolve().parents[1] / 'results'
RUN = RESULTS / 'author-detection-full-20261102'
NAMES = ('gn81', 'roi2', 'wiener3', 'wiener35')


def block(args):
    config, cache, ms, first, last = args
    ref = json.loads((cache/'frames.json').read_text())[str(ms)]
    sim = make_simulator(str(config), ms)
    psf = sim.get_psf(81)
    psf = psf / psf.sum()
    ys, xs = positions()
    yi, xi = ys.astype(int), xs.astype(int)
    fit = WeightedPSFFit(psf, (1024, 1024), ys, xs)
    disk = disk_kernel(2)
    for fi in range(first, last):
        seed, digest = ref[fi]
        dest = cache/f'{ms}-{fi}.npz'
        if dest.exists():
            with np.load(dest) as z:
                if str(z['sha256']) != digest or z['scores'].shape != (4, 1600):
                    raise ValueError(dest)
            continue
        img, labels = seeded_frame(sim, seed)
        if hashlib.sha256(img.tobytes()).hexdigest() != digest:
            raise ValueError(f'frame mismatch at {ms} ms, frame {fi}')
        gn, trace = fit.fit(img, variance='paper')
        scores = np.stack([gn, fftconvolve(img, disk, mode='same')[yi, xi],
                           *[wiener(img, psf, balance=k, clip=False)[yi, xi] for k in (3, 35)]])
        if not np.isfinite(scores).all():
            raise ValueError('non-finite score')
        tmp = dest.with_suffix('.partial.npz')
        np.savez(tmp, scores=scores, labels=labels.ravel(), sha256=digest,
                 iterations=len(trace), image=img)
        tmp.replace(dest)
    return (ms, first, last)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--workers', type=int, default=1)
    p.add_argument('--original', action='store_true', help='read frame hashes from original run')
    args = p.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    config = json.loads((RUN/'run.json').read_text())['config']
    if hashlib.sha256(args.config.read_bytes()).hexdigest() != config['config_sha256']:
        raise ValueError('configuration hash mismatch')
    if args.original:
        refs = {}
        for ms in EXPOSURES_MS:
            raw = json.loads((RUN/f'{ms}ms.json').read_text())
            refs[ms] = list(zip(raw['frame_seeds'], raw['image_sha256'], strict=True))
        manifest = json.dumps(refs, indent=1)+'\n'
    else:
        manifest = (RESULTS/'detection-replay-20261215/frames.json').read_text()
    (args.cache/'frames.json').write_text(manifest)
    jobs = [(args.config, args.cache, ms, i, i+20)
            for ms in EXPOSURES_MS for i in range(0, 120, 20)]
    with ProcessPoolExecutor(args.workers) as pool:
        for done in pool.map(block, jobs):
            print('Completed', *done, flush=True)


if __name__ == '__main__':
    main()
