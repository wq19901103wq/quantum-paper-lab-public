"""Measure the public simulator's finite-grid PSF mismatch without camera noise.

The integration notebook requests get_psf(41); image generation runs the same
optics on a 2*camera_size padded grid. Both are retained, never silently swapped.
"""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import time

import numpy as np

from author_detection import make_simulator, positions, WeightedPSFFit


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    sim = make_simulator(args.config, 20, 1024, 40)
    optics = sim.get_library().simulateOptics
    optics.argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.c_int,
                      ctypes.c_int, ctypes.c_double, ctypes.c_double]
    optics.restype = None
    config_text = args.config.read_text()
    # This value is the public integration config's lightSourceStdev, in pixels.
    import re
    sigma = float(re.search(r'lightSourceStdev\s*=\s*([\d.eE+-]+)', config_text)[1])
    n, mid = 2048, 1024
    yy, xx = np.ogrid[:n, :n]
    single = np.exp(-((yy - mid) ** 2 + (xx - mid) ** 2) / (2 * sigma ** 2))
    single /= 2 * np.pi * sigma ** 2
    optics(single.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), n, n, 4.6 / 31.25, 1.)
    arrays, rows = {'full_single_psf': single}, []
    for width in (41, 81):
        half = width // 2
        small = sim.get_psf(width)
        small /= small.sum()
        crop = single[mid-half:mid+half+1, mid-half:mid+half+1].copy()
        normalized = crop / crop.sum()
        arrays[f'psf{width}'], arrays[f'crop{width}'] = small, crop
        rows.append(dict(width=width, retained_mass=float(crop.sum()),
                         l1_shape_difference=float(np.abs(small-normalized).sum()),
                         relative_l2_shape_difference=float(np.linalg.norm(small-normalized) / np.linalg.norm(normalized)),
                         matched_filter_amplitude=float(np.sum(small * crop) / np.sum(small ** 2)),
                         normalized_adjacent_overlap=float(np.sum(small[:, 20:] * small[:, :-20]) / np.sum(small ** 2))))
    # A noiseless array tests the whole fit, including tails from other sites.
    ys, xs = positions(1024, 40)
    truth = np.random.default_rng(20261102).random(len(ys)) < .55
    source = np.zeros((n, n))
    radius = int(np.ceil(sigma * np.sqrt(1500.)))
    gy, gx = np.mgrid[-radius:radius+1, -radius:radius+1]
    gaussian = np.exp(-(gy ** 2 + gx ** 2) / (2 * sigma ** 2)) / (2 * np.pi * sigma ** 2)
    for y, x in zip(ys[truth].astype(int) + 512, xs[truth].astype(int) + 512):
        source[y-radius:y+radius+1, x-radius:x+radius+1] += gaussian
    optics(source.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), n, n, 4.6 / 31.25, 1.)
    photons = (1 - np.sqrt(1 - .65 ** 2)) / 2 * 28000 * .02 * .86
    camera_signal = source[512:1536, 512:1536]
    image = 200. + photons / .11 * camera_signal
    fitted = []
    for name in ('psf41', 'crop41', 'psf81', 'crop81'):
        fit = WeightedPSFFit(arrays[name], image.shape, ys, xs)
        scores, trace = fit.fit(image, 'paper')
        scores *= .11
        arrays[name + '_electrons'] = scores
        fitted.append(dict(psf=name, occupied_mean_e=float(scores[truth].mean()),
                           empty_mean_e=float(scores[~truth].mean()),
                           occupied_std_e=float(scores[truth].std()),
                           empty_std_e=float(scores[~truth].std()), trace=trace))
        del fit
    arrays.update(truth=truth, noiseless_camera=image)
    np.savez_compressed(args.output / 'arrays.npz', **arrays)
    result = dict(scope='Noiseless diagnostic of public integration configuration; not a paper benchmark',
                  config_sha256=hashlib.sha256(args.config.read_bytes()).hexdigest(),
                  camera_size=1024, optics_size=2048, grid=40, seed=20261102,
                  source_sigma_pixels=sigma, expected_electrons=photons,
                  full_psf_mass=float(single.sum()), occupied_sites=int(truth.sum()),
                  camera_captured_mass=float(camera_signal.sum()), psf_comparison=rows,
                  fits=fitted, elapsed_seconds=time.perf_counter()-started)
    (args.output / 'metrics.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
