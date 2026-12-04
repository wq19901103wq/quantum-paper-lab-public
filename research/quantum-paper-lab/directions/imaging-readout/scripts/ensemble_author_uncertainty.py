"""Frozen ensemble calibration and jitter uncertainty from author's plots.ipynb.

Matches the sequential notebook RNG: seed 42, unused sigma=.9 draw, then
sigma=0,.2,.4,.6,.8 draws over the full (40,10000,48) array, clipping at .001.
This reproduces a top-to-bottom cell sequence, not an unknown interactive state.
"""
import argparse
import json
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy.special import ndtr

from ensemble_author_inference import load_neural_classes, sha


def calibration(mean, variance, labels):
    """Notebook's one-sided PIT coverage, not central confidence intervals."""
    levels = np.linspace(.01, .99, 10)
    # Author computes sigma and label in float32 before numpy's normal CDF.
    sigma = np.sqrt(np.maximum(variance.astype(np.float32), np.float32(1e-12)))
    pit = ndtr((labels.astype(np.float32)[:, None]-mean.astype(np.float32))/sigma)
    coverage = (pit[:, :, None] <= levels).mean(axis=1)
    return dict(nominal_levels=levels.tolist(), empirical_cdf=coverage.tolist(),
                rms_calibration_error=np.sqrt(np.mean((coverage-levels)**2, axis=1)).tolist())


def decompose(model, x):
    outputs = torch.stack([member(x) for member in model.models])
    means, variances = outputs.chunk(2, dim=-1)
    mean = means.mean(dim=0)
    aleatoric = variances.mean(dim=0)
    epistemic = means.square().mean(dim=0)-mean.square()
    return mean, aleatoric, epistemic


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'data', 'labels', 'ensemble', 'clean-result', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--threads', type=int, default=1)
    parser.add_argument('--batch-size', type=int, default=128)
    parser.add_argument('--points', type=int, default=40)
    parser.add_argument('--samples-per-point', type=int, default=10000)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    assert 1 <= args.points <= 40 and 1 <= args.samples_per_point <= 10000
    args.output.mkdir(parents=True, exist_ok=args.resume)
    start = time.perf_counter()
    torch.set_num_threads(args.threads)
    omissions = load_neural_classes(args.source.resolve())
    model = torch.load(args.ensemble, map_location='cpu', weights_only=False).eval()
    raw, labels = np.load(args.data), np.load(args.labels)
    assert raw.shape == (40, 10000, 48) and labels.shape == (40,)
    hashes = {name: sha(getattr(args, name)) for name in ('data', 'labels', 'ensemble')}
    clean_run = json.loads((args.clean_result/'run.json').read_text())
    assert all(clean_run['input_hashes'][k] == v for k, v in hashes.items())
    with np.load(args.clean_result/'predictions.npz') as z:
        clean = calibration(z['ensemble_mean'], z['ensemble_variance'], z['delta'])
    (args.output/'clean-calibration.json').write_text(json.dumps(clean, indent=2))
    identity = dict(input_hashes=hashes, points=args.points,
                    samples_per_point=args.samples_per_point, seed=42,
                    noise_stds=[0., .2, .4, .6, .8], discarded_initial_sigma=.9,
                    batch_size=args.batch_size, torch=torch.__version__,
                    source_hashes={n: sha(args.source/'ml'/n) for n in ('models.py', 'layers.py', 'data.py')})
    identity_file = args.output/'identity.json'
    if identity_file.exists():
        assert json.loads(identity_file.read_text()) == identity, 'Resume identity mismatch'
    else:
        identity_file.write_text(json.dumps(identity, indent=2))
    rng = np.random.RandomState(42)
    # Unused in the notebook; it still advances the global generator.
    rng.normal(0., .9, size=raw.shape)
    records, probes = [], []
    for noise_index, sigma in enumerate(identity['noise_stds']):
        noisy = (raw+rng.normal(0., sigma, size=raw.shape)).clip(min=.001).astype(np.float32)
        points = []
        for k, delta in enumerate(labels[:args.points]):
            stem = args.output/f'noise-{noise_index}-point-{k:02d}'
            path, meta_path = stem.with_suffix('.npz'), stem.with_suffix('.json')
            if path.exists() and meta_path.exists():
                meta = json.loads(meta_path.read_text())
                with np.load(path) as z:
                    arrays = {n: z[n] for n in z.files}
            else:
                begin = time.perf_counter()
                chunks = []
                with torch.inference_mode():
                    for offset in range(0, args.samples_per_point, args.batch_size):
                        x = torch.from_numpy(noisy[k, offset:min(offset+args.batch_size, args.samples_per_point)])
                        mu, al, ep = decompose(model, x)
                        if offset == 0:
                            expected_mu, expected_var = model(x)
                            torch.testing.assert_close(mu, expected_mu, rtol=1e-5, atol=1e-6)
                            torch.testing.assert_close(al+ep, expected_var, rtol=1e-5, atol=2e-6)
                        chunks.append([v.numpy().ravel() for v in (mu, al, ep)])
                arrays = {n: np.concatenate([c[i] for c in chunks])
                          for i, n in enumerate(('mean', 'aleatoric', 'epistemic'))}
                assert all(np.isfinite(v).all() for v in arrays.values())
                assert np.all(arrays['aleatoric'] > 0) and arrays['epistemic'].min() > -1e-5
                # Keep floating-point cancellation; do not silently clamp author formula.
                meta = dict(inference_seconds=time.perf_counter()-begin)
                with (args.output/'point.tmp').open('wb') as f:
                    np.savez_compressed(f, **arrays)
                (args.output/'point.tmp').replace(path)
                meta_path.write_text(json.dumps(meta))
            row = dict(delta=float(delta), samples=args.samples_per_point,
                       aleatoric=float(arrays['aleatoric'].mean()),
                       epistemic=float(arrays['epistemic'].mean()),
                       total=float((arrays['aleatoric']+arrays['epistemic']).mean()),
                       rmse=float(np.sqrt(np.mean((arrays['mean'].astype(float)-delta)**2))),
                       inference_seconds=meta['inference_seconds'])
            points.append(row)
            print(json.dumps(dict(noise_sigma=sigma, **row)), flush=True)
            (args.output/'progress.json').write_text(json.dumps(dict(noise_sigma=sigma, completed_points=k+1, latest=row), indent=2))
        records.append(dict(noise_sigma=sigma, points=points,
                            summary={n: float(np.mean([r[n] for r in points])) for n in ('aleatoric', 'epistemic', 'total', 'rmse')}))
    metrics = dict(primary_metric='Mean aleatoric/epistemic/total predictive variance per detuning; gamma=1',
                   records=records, clean_calibration=clean,
                   calibration_definition='RMS deviation of empirical PIT CDF at 10 levels .01..99; not central interval coverage',
                   paper_reproduced=False,
                   completed_scope='Author clean-weight jitter uncertainty and clean PIT calibration; no retraining')
    (args.output/'metrics.json').write_text(json.dumps(metrics, indent=2))
    run = dict(status='passed', command=sys.argv, scope=metrics['completed_scope'], paper_reproduced=False,
               source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471',
               source_url='https://github.com/amanuelanteneh/ensemble-param-est',
               paper_version='https://arxiv.org/html/2509.10756v3', identity=identity,
               compatibility_omissions=omissions, training_performed=False,
               platform=platform.platform(), numpy=np.__version__, threads=args.threads,
               current_invocation_wall_seconds=time.perf_counter()-start,
               inference_seconds=sum(p['inference_seconds'] for r in records for p in r['points']),
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),
               limitations=['Notebook random state depends on cell execution order; top-to-bottom sequence used',
                            'No author numerical OOD arrays or coverage arrays available for pointwise comparison',
                            'Clean calibration reuses saved full-test predictions',
                            'Predictive variance is not empirical squared estimation error'])
    (args.output/'run.json').write_text(json.dumps(run, indent=2))


if __name__ == '__main__':
    main()
