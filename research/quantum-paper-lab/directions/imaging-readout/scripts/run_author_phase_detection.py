"""Replay saved author optical frames and compare Wei SR with/without phase.

Each regenerated image must exactly match the original hash and labels. Frame
outputs are atomic and resumable. Optimization failures are retained and prevent
an all-frame classification claim; no truth-assisted fallback is used.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

import numpy as np

from author_detection import make_simulator, positions, seeded_frame
from author_phase_detection import PhaseStateReconstruction
from run_author_detection import write_json
from run_atom_detection import evaluate


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--exposures', type=float, nargs='+')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    baseline, out = args.baseline.resolve(), args.output.resolve()
    original = json.loads((baseline / 'run.json').read_text())
    cfg = original['config']
    exposures = args.exposures or cfg['exposures_ms']
    if any(e not in cfg['exposures_ms'] for e in exposures):
        parser.error('exposures must exist in the baseline')
    if digest(args.config) != cfg['config_sha256']:
        raise ValueError('camera configuration differs from baseline')
    commit = subprocess.check_output(['git', '-C', str(args.source), 'rev-parse', 'HEAD'], text=True).strip()
    diff = subprocess.check_output(['git', '-C', str(args.source), 'diff', '--', 'src'], text=True)
    if commit != cfg['source_commit'] or diff != cfg['source_diff']:
        raise ValueError('optical simulator source differs from baseline')
    if out.exists() and not args.resume:
        parser.error('output exists; choose a new directory or --resume')
    out.mkdir(parents=True, exist_ok=True)
    os.environ['LIBICS_CONFIG_DIR'] = str(out / 'libics-config')
    os.environ['MPLCONFIGDIR'] = str(out / 'mpl-config')
    os.environ['NUMBA_NUM_THREADS'] = '1'
    import state_reconstruction
    import libics

    modules = [Path(state_reconstruction.__file__).parent / 'est/trafo_est.py',
               Path(state_reconstruction.__file__).parent / 'gen/trafo_gen.py',
               Path(libics.__file__).parent / 'tools/math/optimize.py']
    config = dict(baseline=str(baseline), baseline_run_sha256=digest(baseline / 'run.json'),
                  exposures_ms=exposures, phase_search_range=1,
                  phase_subimage_shape='author default: PSF shape',
                  phase_subsite_shape='author default: max(round(PSF shape / spacing), 3)',
                  psf_supersample=1, phase_ref_site=[0, 0],
                  thresholds='20 original independent calibration frames per method',
                  source_sha256={p.name: digest(p) for p in modules})
    for name in ('run_author_phase_detection.py', 'author_phase_detection.py',
                 'author_detection.py', 'run_atom_detection.py', 'detection_protocol.py'):
        config['source_sha256'][name] = digest(Path(__file__).with_name(name))
    path = out / 'run.json'
    if path.exists():
        run = json.loads(path.read_text())
        if run['config'] != config:
            raise ValueError('saved phase run configuration/source differs')
    else:
        run = dict(status='running', paper_reproduced=False, config=config,
                   started_at=time.time(), command=sys.argv, platform=platform.platform(),
                   scope='Wei phase estimation added to identical saved optical/CMOS frames',
                   limitations=[
                       'Public camera config is not confirmed as the paper data config.',
                       'Integer-pixel phase and 61px projector are explicit local settings.',
                       'Threshold calibration differs from paper histogram intersections.',
                       'Runtime measured with other workloads, not a hardware speed comparison.'])
    run['pid'] = os.getpid()
    write_json(path, run)
    ys, xs = positions(cfg['size'], cfg['grid'], cfg['spacing'])
    n = cfg['calib_frames'] + cfg['test_frames']
    all_rows, all_summaries = [], []
    for exposure in exposures:
        tag = f'{exposure:g}ms'
        saved = json.loads((baseline / f'{tag}.json').read_text())
        with np.load(baseline / f'{tag}-scores.npz') as data:
            labels, npr = data['labels'], data['sr_npr']
        frames_dir = out / tag
        frames_dir.mkdir(exist_ok=True)
        sim = make_simulator(args.config, exposure, cfg['size'], cfg['grid'], cfg['fill'])
        with np.load(baseline / f'{tag}-frame0.npz') as data:
            psf = data['psf41']
        model = PhaseStateReconstruction(psf, ys, xs, cfg['spacing'], cfg['sr_projector_size'])
        scores, infos = [], []
        for fi in range(n):
            frame_path = frames_dir / f'frame{fi:03d}.npz'
            if frame_path.exists():
                with np.load(frame_path) as data:
                    score, info = data['scores'], json.loads(str(data['info']))
            else:
                started = time.perf_counter()
                cached = baseline / f'{tag}-frame{fi}.npz'
                if cached.exists():
                    with np.load(cached) as data:
                        image, truth = data['image'], data['labels']
                    origin = 'saved image'
                else:
                    image, truth = seeded_frame(sim, saved['frame_seeds'][fi])
                    origin = 'seeded regeneration'
                generation_seconds = time.perf_counter() - started
                image_hash = hashlib.sha256(image.tobytes()).hexdigest()
                if image_hash != saved['image_sha256'][fi] or not np.array_equal(truth, labels[fi]):
                    raise ValueError(f'{tag} frame {fi}: regenerated image or labels differ')
                centered = image.astype(float) - cfg['nominal_offset_adu']
                if fi in (0, n - 1):
                    np.testing.assert_allclose(model.scores(centered), npr[fi], rtol=1e-12, atol=1e-9)
                info = dict(frame=fi, seed=saved['frame_seeds'][fi], image_sha256=image_hash,
                            image_origin=origin, generation_seconds=generation_seconds)
                started = time.perf_counter()
                try:
                    score, phase = model.estimate_scores(centered)
                    if not np.isfinite(score).all():
                        raise ValueError('phase reconstruction returned nonfinite scores')
                    info.update(status='completed', **phase)
                except (RuntimeError, ValueError, IndexError) as error:
                    score = np.full(len(ys), np.nan)
                    info.update(status='failed', error=f'{type(error).__name__}: {error}')
                info['algorithm_seconds'] = time.perf_counter() - started
                temporary = frame_path.with_suffix('.tmp')
                with temporary.open('wb') as stream:
                    np.savez_compressed(stream, scores=score, info=json.dumps(info, allow_nan=False))
                temporary.replace(frame_path)
            scores.append(score)
            infos.append(info)
            if fi % 10 == 0 or fi == n - 1:
                print(json.dumps(dict(exposure_ms=exposure, completed=fi + 1, total=n, **info)), flush=True)
        scores = np.asarray(scores)
        failures = [i['frame'] for i in infos if i['status'] != 'completed']
        summary = dict(exposure_ms=exposure, failed_frames=failures,
                       frames=infos, records=[])
        if not failures:
            split = cfg['calib_frames']
            for method, values in [('sr_phase', scores), ('sr_npr', npr)]:
                row = evaluate(values[:split], labels[:split], values[split:], labels[split:])
                row.update(exposure_ms=exposure, algorithm=method,
                           false_positive_rate=row['fp'] / row['empty_sites'],
                           false_negative_rate=row['fn'] / row['occupied_sites'])
                summary['records'].append(row)
            phase_row, npr_row = summary['records']
            phase_wrong = (scores[split:] > phase_row['threshold']) != labels[split:]
            npr_wrong = (npr[split:] > npr_row['threshold']) != labels[split:]
            shifts = np.asarray([i['shift_pixels'] for i in infos])
            summary.update(phase_only_errors=int((phase_wrong & ~npr_wrong).sum()),
                           npr_only_errors=int((npr_wrong & ~phase_wrong).sum()),
                           nonzero_shift_test_frames=int((np.max(np.abs(shifts[split:]), axis=1) > 1e-8).sum()),
                           shift_pixels_max_abs=float(np.abs(shifts[split:]).max()),
                           mean_algorithm_seconds=float(np.mean([i['algorithm_seconds'] for i in infos[split:]])))
            np.savez_compressed(out / f'{tag}-scores.npz', sr_phase=scores, sr_npr=npr,
                                labels=labels, shift_pixels=shifts,
                                phase_wrong_by_frame=phase_wrong.sum(axis=1),
                                npr_wrong_by_frame=npr_wrong.sum(axis=1))
        write_json(out / f'{tag}.json', summary)
        all_rows.extend(summary['records'])
        all_summaries.append({k: v for k, v in summary.items() if k not in ('frames', 'records')})
        write_json(out / 'metrics.json', dict(paper_reproduced=False, records=all_rows,
                                              exposures=all_summaries))
        print(json.dumps({k: v for k, v in summary.items() if k != 'frames'}), flush=True)
    run.update(status='completed' if not any(s['failed_frames'] for s in all_summaries) else 'completed_with_failures',
               elapsed_seconds=time.time() - run['started_at'],
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss *
                              (1 if platform.system() == 'Darwin' else 1024))
    write_json(path, run)


if __name__ == '__main__':
    main()
