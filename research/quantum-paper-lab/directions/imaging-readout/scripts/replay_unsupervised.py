"""Run the Fig. 7 unsupervised Wiener variant on the same regenerated frames."""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from skimage.restoration import unsupervised_wiener
from author_detection import positions

BASE = Path(__file__).resolve().parents[1]/'results'


def run(task):
    cache, ms, fi, seed, digest = task
    target = cache/f'unsupervised-{ms}-{fi}.npy'
    if target.exists():
        return
    with np.load(cache/f'{ms}-{fi}.npz') as src:
        img = src['image']
    if hashlib.sha256(img.tobytes()).hexdigest() != digest:
        raise ValueError('wrong image')
    with np.load(BASE/'detection-threshold-20261215/frames.npz') as data:
        psf = data['psf81']
    image, _ = unsupervised_wiener(img, psf, clip=False, rng=seed)
    ys, xs = positions()
    scores = image[ys.astype(int), xs.astype(int)]
    if not np.isfinite(scores).all():
        raise ValueError('non-finite score')
    tmp = target.with_suffix('.partial.npy')
    np.save(tmp, scores)
    tmp.replace(target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()
    manifest = json.loads((args.cache/'frames.json').read_text())
    jobs = [(args.cache, ms, fi, seed, digest) for ms, refs in manifest.items()
            for fi, (seed, digest) in enumerate(refs)]
    with ProcessPoolExecutor(args.workers) as pool:
        for n,_ in enumerate(pool.map(run, jobs), 1):
            if n % 100 == 0:
                print(n, flush=True)
