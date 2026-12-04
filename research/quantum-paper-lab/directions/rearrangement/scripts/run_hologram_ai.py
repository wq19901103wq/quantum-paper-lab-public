"""Reduced-grid Fig. 3 run with public WGS and physically projected evaluation."""
import argparse
import json
import hashlib
import sys
import platform
import resource
import statistics as stats
import time
from pathlib import Path

import numpy as np
import torch

from hologram_ai import (HologramCNN, encode_input, evaluate_prediction,
                         make_targets, train, wgs_field)

ROOT = Path(__file__).resolve().parents[1]


def build_dataset(count, n_spots, image, iterations, seed, expand=8):
    """生成 (inputs, targets, wgs_seconds_per_sample, raw samples)。"""
    rng = np.random.default_rng(seed)
    inputs = np.zeros((count, 2, image, image), dtype=np.float32)
    targets = np.zeros((count, 2, image, image), dtype=np.float32)
    samples = []
    wgs_seconds = []
    teacher_diagnostics = []
    for i in range(count):
        ys, xs, weights, _ = make_targets(n_spots, rng, image)
        started = time.perf_counter()
        amp, phi, _, phases, diagnostic = wgs_field(
            weights, ys, xs, image, iterations=iterations, seed=seed + i, expand=expand)
        teacher_diagnostics.append(diagnostic)
        wgs_seconds.append(time.perf_counter() - started)
        inputs[i] = encode_input(weights, phases, ys, xs, image)
        targets[i] = np.stack([amp, phi])
        samples.append(dict(ys=ys.tolist(), xs=xs.tolist(),
                            weights=weights.tolist(), phases=phases.tolist()))
        if (i+1) % 16 == 0 or i == 0:
            print(json.dumps({'generated': i+1, 'total': count, **diagnostic}), flush=True)
    return inputs, targets, stats.median(wgs_seconds), samples, teacher_diagnostics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=int, default=128,
                        help='SLM/全息图与位置域图像边长（论文 1024，本地缩小）')
    parser.add_argument('--spots', type=int, default=48,
                        help='每个样本的光镸数（论文数千，本地缩小）')
    parser.add_argument('--dataset-size', type=int, default=240)
    parser.add_argument('--wgs-iterations', type=int, default=100)
    parser.add_argument('--epochs', type=int, default=30)
    parser.add_argument('--expand', type=int, default=8)
    parser.add_argument('--threads', type=int, default=1)
    parser.add_argument('--batch', type=int, default=16)
    parser.add_argument('--lr', type=float, default=1e-3)
    parser.add_argument('--seed', type=int, default=20261028)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if any(p.exists() for p in (args.output, args.output.with_suffix('.dataset.npz'),
                               args.output.with_suffix('.samples.json'), args.output.with_suffix('.pt'))):
        parser.error('Choose a new output file; previous results are retained')
    if args.dataset_size < 5:
        parser.error('Need at least five samples')
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    inputs, targets, wgs_seconds, samples, diagnostics = build_dataset(
        args.dataset_size, args.spots, args.image,
        args.wgs_iterations, args.seed, args.expand)
    np.savez_compressed(args.output.with_suffix('.dataset.npz'), inputs=inputs, targets=targets)
    args.output.with_suffix('.samples.json').write_text(json.dumps(samples))
    split = int(0.8 * args.dataset_size)
    model = HologramCNN(args.image)
    losses = train(model, torch.from_numpy(inputs[:split]),
                   torch.from_numpy(targets[:split]),
                   epochs=args.epochs, batch=args.batch, lr=args.lr, seed=args.seed)
    torch.save({'model': model.state_dict(), 'config': vars(args) | {'output': str(args.output)}},
               args.output.with_suffix('.pt'))
    model.eval()
    with torch.no_grad():
        test_inputs = torch.from_numpy(inputs[split:])
        t0 = time.perf_counter()
        pred = model(test_inputs).numpy()
        forward_seconds = (time.perf_counter() - t0) / len(test_inputs)
    metrics, unprojected, teachers = [], [], []
    for i in range(len(test_inputs)):
        sample = samples[split + i]
        params = [np.array(sample[k]) for k in ('weights', 'phases', 'ys', 'xs')]
        metrics.append(evaluate_prediction(pred[i, 0], pred[i, 1], *params))
        unprojected.append(evaluate_prediction(pred[i, 0], pred[i, 1], *params, project_phase_only=False))
        teachers.append(evaluate_prediction(*targets[split+i], *params))
    # Distinct nonzero coordinates/weights/phases for each count; batch-one latency.
    scaling = {}
    rng = np.random.default_rng(args.seed + 100000)
    for n_spots in (16, 32, 64, 128):
        ys, xs, weights, phases = make_targets(n_spots, rng, args.image, min_spacing=1)
        if len(ys) != n_spots:
            continue
        probe_np = encode_input(weights, phases, ys, xs, args.image)[None]
        probe = torch.from_numpy(probe_np)
        with torch.no_grad():
            model(probe)
            elapsed = []
            for _ in range(10):
                t0 = time.perf_counter()
                model(probe)
                elapsed.append(time.perf_counter()-t0)
        scaling[n_spots] = {'median_seconds': stats.median(elapsed),
                            'times_seconds': elapsed,
                            'input_sha256': hashlib.sha256(probe_np.tobytes()).hexdigest(),
                            'actual_spots': len(ys), 'nonzero_pixels': int(np.count_nonzero(probe_np))}
    summary = {key: float(np.mean([m[key] for m in metrics]))
               for key in metrics[0]}
    result = dict(
        paper='https://doi.org/10.1103/2ym8-vs82',
        paper_version='PRL 135, 060602 (2025), arXiv:2412.14647v1 (2024-12-19), '
                      'Fig.3 AI model: WGS supervision, position-domain encoding, '
                      'fully-convolutional CNN, L1 amplitude + L2 phase loss',
        paper_reproduced=False,
        scope='Reference AI hologram generation at reduced scale (CPU): WGS '
              'supervision and fully-convolutional CNN evaluated with paper-style '
              'physics metrics',
        config=dict(image=args.image, spots=args.spots,
                    dataset=args.dataset_size, wgs_iterations=args.wgs_iterations,
                    epochs=args.epochs, expand=args.expand, batch=args.batch, lr=args.lr, seed=args.seed, train_split=split,
                    test_split=args.dataset_size - split,
                    cnn_width=(16, 32), loss='L1 amplitude + L2 phase',
                    selection='last epoch, fixed first 80% train / remaining 20% test; no test selection'),
        test_metrics=summary,
        unprojected_diagnostics={k: float(np.mean([m[k] for m in unprojected])) for k in unprojected[0]},
        teacher_cropped_metrics={k: float(np.mean([m[k] for m in teachers])) for k in teachers[0]},
        per_sample_metrics={'physical': metrics, 'unprojected': unprojected, 'teacher': teachers},
        teacher_diagnostics=diagnostics,
        environment={'python': platform.python_version(), 'torch': torch.__version__,
                     'slmsuite': __import__('slmsuite').__version__, 'threads': args.threads},
        wgs_seconds_per_sample=wgs_seconds,
        cnn_forward_seconds=forward_seconds,
        wgs_over_cnn_speedup=wgs_seconds / max(forward_seconds, 1e-12),
        forward_latency_by_spots={str(k): v for k, v in scaling.items()},
        losses=losses,
        limitations=['WGS-Leonardo exponent 0.8, uniform illumination, orthonormal FFT scaling, random static coordinates, fixed dataset, Adam and width are local choices; no author training recipe is available.',
                     'Physical evaluation projects IFFT output onto a phase-only SLM; teacher extraction follows Fig3 but WGS implementation is third-party.',
                     'Local scale is far smaller than the paper (1024 image, 8x '
                     'expansion, thousands of tweezers, 8192-resolution WGS); '
                     'phase is measured in rad; position centroid is in pixels and is not the paper local-position std in nm.',
                     'CNN widths, epochs and dataset size are local defaults; the '
                     'paper does not publish hyperparameters.',
                     'Scalar FFT simulation only: no objective, pupil, aberration '
                     'or SLM response model; experimental assembly is outside this simulation.',
                     'Rearrangement matching/path (Hungarian, ~20-step moves) is '
                     'standard and covered by assignment.py; not re-simulated here.'])
    result['elapsed_seconds'] = time.perf_counter() - started
    result['peak_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as out:
        json.dump(result, out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write('\n')
    # The unified experiment runner owns run.json when present.
    run_path = args.output.parent / 'run.json'
    if not run_path.exists():
        with run_path.open('x') as out:
            json.dump(dict(status='passed', exit_code=0, command=[sys.executable, *sys.argv],
                           scope=result['scope'], paper_reproduced=False,
                           elapsed_seconds=result['elapsed_seconds']), out, indent=2)
            out.write('\n')
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ('losses', 'per_sample_metrics', 'teacher_diagnostics')}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
