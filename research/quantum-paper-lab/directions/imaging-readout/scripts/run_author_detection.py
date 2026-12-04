"""Compare detection on the public author CMOS simulator, with resumable exposures.

Run from the project root. The public integration config must be supplied;
LIBICS_CONFIG_DIR and MPLCONFIGDIR are kept inside the output directory. No
training is involved. Per-frame scores/labels and first/last images are retained.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import time

import numpy as np
from scipy.signal import fftconvolve
from skimage.restoration import richardson_lucy, wiener

from author_detection import (make_simulator, seeded_frame, positions,
                              StateReconstruction, WeightedPSFFit)
from atom_detection import disk_kernel
from run_atom_detection import evaluate


def write_json(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    temp.replace(path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, required=True)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--exposures', type=float, nargs='+', default=[5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80])
    p.add_argument('--calib-frames', type=int, default=20)
    p.add_argument('--test-frames', type=int, default=100)
    p.add_argument('--seed', type=int, default=20261102)
    p.add_argument('--size', type=int, default=1024)
    p.add_argument('--grid', type=int, default=40)
    p.add_argument('--resume', action='store_true')
    args = p.parse_args()
    out = args.output.resolve()
    if out.exists() and not args.resume:
        p.error('output exists; use a new directory or --resume')
    if min(args.calib_frames, args.test_frames) < 1:
        p.error('calibration and test sets must be nonempty')
    out.mkdir(parents=True, exist_ok=True)
    os.environ['LIBICS_CONFIG_DIR'] = str(out / 'libics-config')
    os.environ['MPLCONFIGDIR'] = str(out / 'mpl-config')
    os.environ['NUMBA_NUM_THREADS'] = '1'
    config = dict(exposures_ms=args.exposures, calib_frames=args.calib_frames,
                  test_frames=args.test_frames, seed=args.seed, size=args.size,
                  grid=args.grid, spacing=20, fill=.55, gain_e_per_adu=.11,
                  read_sigma_adu=4., nominal_offset_adu=200.,
                  psf_gn_sr_size=41, psf_deconv_size=81, sr_projector_size=61,
                  config_sha256=hashlib.sha256(args.config.read_bytes()).hexdigest(),
                  source_commit=subprocess.check_output(['git', '-C', str(args.source),
                                                          'rev-parse', 'HEAD'], text=True).strip(),
                  source_diff=subprocess.check_output(['git', '-C', str(args.source),
                                                       'diff', '--', 'src'], text=True))
    for name in ('author_detection.py', 'run_author_detection.py', 'detection_protocol.py'):
        config[name + '_sha256'] = hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
    run_path = out / 'run.json'
    if run_path.exists():
        run = json.loads(run_path.read_text())
        if run['config'] != config:
            raise ValueError('configuration or code differs from saved run')
    else:
        run = dict(status='running', paper_reproduced=False, config=config,
                   platform=platform.platform(), pid=os.getpid(), started_at=time.time(),
                   scope='Author optical/CMOS simulation, original Wei NPR, local GN reconstruction',
                   limitations=[
                       'Public integration camera config is not confirmed as the paper data config.',
                       '20 independent calibration frames by default; threshold minimizes held-out protocol calibration error, not paper histogram fits.',
                       'Wiener/RL site-pixel extraction and 81px PSF are explicit local choices.',
                       'GN is a local global IRLS/CG reconstruction, not author code; both variance interpretations retained.',
                       'SR uses known lattice phase; phase estimation variant is not run.',
                       'No hardware timings or full Fisher-information bound are reproduced.'])
    run['pid'] = os.getpid()
    write_json(run_path, run)
    ys, xs = positions(args.size, args.grid)
    yi, xi = ys.astype(int), xs.astype(int)
    disk = disk_kernel(5)
    all_records, setup_seconds = [], []
    for ei, exposure in enumerate(args.exposures):
        tag = f'{exposure:g}ms'
        result_path = out / (tag + '.json')
        if result_path.exists():
            saved = json.loads(result_path.read_text())
            all_records.extend(saved['records'])
            setup_seconds.append(saved['setup_seconds'])
            continue
        started = time.perf_counter()
        sim = make_simulator(args.config, exposure, args.size, args.grid)
        psf41 = sim.get_psf(41)
        psf81 = sim.get_psf(81)
        psf41, psf81 = psf41 / psf41.sum(), psf81 / psf81.sum()
        projector = StateReconstruction(psf41, ys, xs)
        fitter = WeightedPSFFit(psf41, (args.size, args.size), ys, xs)
        setup_elapsed = time.perf_counter() - started
        methods = ('roi', 'wiener10', 'rl2', 'rl3', 'rl4', 'sr_npr', 'gn_paper', 'gn_camera')
        n = args.calib_frames + args.test_frames
        scores = {method: np.empty((n, args.grid ** 2)) for method in methods}
        seconds = {method: np.empty(n) for method in methods}
        labels = np.empty((n, args.grid ** 2), dtype=bool)
        generation_seconds, traces, image_hashes, frame_seeds = [], [], [], []
        for fi in range(n):
            seed = args.seed + ei * 100000 + fi
            frame_seeds.append(seed)
            tic = time.perf_counter()
            image, labels[fi] = seeded_frame(sim, seed)
            generation_seconds.append(time.perf_counter() - tic)
            image_hashes.append(hashlib.sha256(image.tobytes()).hexdigest())
            if fi in (0, n - 1):
                np.savez_compressed(out / f'{tag}-frame{fi}.npz', image=image,
                                    labels=labels[fi], psf41=psf41, psf81=psf81)
            frame_traces = {}
            for method in methods:
                tic = time.perf_counter()
                if method == 'roi':
                    value = fftconvolve(image, disk, mode='same')[yi, xi]
                elif method == 'wiener10':
                    value = wiener(image, psf81, balance=10, clip=False)[yi, xi]
                elif method.startswith('rl'):
                    value = richardson_lucy(image.astype(float), psf81,
                                           num_iter=int(method[-1]), clip=False)[yi, xi]
                elif method == 'sr_npr':
                    value = projector.scores(image.astype(float) - 200.)
                else:
                    value, trace = fitter.fit(image, variance=method.split('_')[1])
                    frame_traces[method] = trace
                seconds[method][fi] = time.perf_counter() - tic
                scores[method][fi] = value
            traces.append(frame_traces)
            if fi % 10 == 0 or fi == n - 1:
                print(json.dumps(dict(exposure_ms=exposure, frame=fi + 1, total=n,
                    simulator_seconds=generation_seconds[-1],
                    algorithm_seconds={k: float(v[fi]) for k, v in seconds.items()},
                    occupied=int(labels[fi].sum())), ensure_ascii=False), flush=True)
        np.savez_compressed(out / (tag + '-scores.npz'), labels=labels,
                            **scores, **{k + '_seconds': v for k, v in seconds.items()})
        rows = []
        for method in methods:
            split = args.calib_frames
            row = evaluate(scores[method][:split], labels[:split], scores[method][split:], labels[split:])
            row.update(algorithm=method, exposure_ms=exposure,
                       false_positive_rate=row['fp'] / row['empty_sites'],
                       false_negative_rate=row['fn'] / row['occupied_sites'],
                       runtime_seconds=float(seconds[method][split:].mean()))
            if method.startswith('gn'):
                row.update(empty_mean_e=row['empty_mean'] * .11,
                           occupied_mean_e=row['occupied_mean'] * .11,
                           empty_var_e2=row['empty_var'] * .11 ** 2,
                           occupied_var_e2=row['occupied_var'] * .11 ** 2)
            rows.append(row)
            print(json.dumps(row), flush=True)
        saved = dict(records=rows, setup_seconds=setup_elapsed,
                     generation_seconds=generation_seconds, frame_seeds=frame_seeds,
                     image_sha256=image_hashes, gn_traces=traces)
        write_json(result_path, saved)
        all_records.extend(rows)
        setup_seconds.append(setup_elapsed)
        write_json(out / 'metrics.json', dict(paper_reproduced=False, completed_exposures=ei + 1,
                                              records=all_records))
    run.update(status='completed', elapsed_seconds=time.time() - run['started_at'],
               setup_seconds=setup_seconds,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss *
                              (1 if platform.system() == 'Darwin' else 1024))
    write_json(run_path, run)


if __name__ == '__main__':
    main()
