"""Evaluate released Fig.4/5/6 noisy-input models of arXiv:2509.10756v3.

The notebook's feature noise is generated over the entire original test array
before any slicing, including for smoke runs. Checkpoints are saved per point.
Bayes on noisy observations deliberately retains the author's noiseless
likelihood; this is not a noise-aware optimal Bayes estimator.
"""
import argparse
import importlib.util
import json
import platform
import resource
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy.integrate import cumulative_trapezoid

from ensemble_author_inference import load_neural_classes, sha
from ensemble_author_test import bayes_mean


MODELS = {
    'feature': {
        'single': ('129589046160618173', 'm-de9a8ca91dd045abaac1c119316653c5'),
        'ensemble': ('317560054260808253', 'm-47efdcffdd96488385fe2ce39f68b7ee'),
        'logged': {'single': .24286618828773499, 'ensemble': .23870894312858582}},
    'label': {
        'single': ('129589046160618173', 'm-645a059002634f4188244686ff2b170d'),
        'ensemble': ('317560054260808253', 'm-8f0e7508b7a74aac8f1b6e8a1bb32c31'),
        'logged': {'single': .22534441947937012, 'ensemble': .21187534928321838}},
    'adversarial': {
        'single': ('129589046160618173', 'm-6988f0da9d5f4e8899043ecaa10410c2'),
        'ensemble': ('317560054260808253', 'm-ac7acaf54fe64601a2e6d329128936a1'),
        # This run's logged RMSE is on clean data, not the Fig.6 noisy test.
        'logged': {}}}


def point_metrics(predictions, delta):
    result = {}
    for name, values in predictions.items():
        if not name.endswith('_mean'):
            continue
        err = np.asarray(values, dtype=float)-delta
        result[name[:-5]] = dict(rmse=float(np.sqrt(np.mean(err**2))),
                                bias=float(err.mean()), variance=float(np.var(err)))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'data', 'labels', 'models-root', 'clean-result', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--condition', choices=MODELS, required=True)
    p.add_argument('--batch-size', type=int, default=128)
    p.add_argument('--threads', type=int, default=2)
    p.add_argument('--points', type=int, default=40)
    p.add_argument('--samples-per-point', type=int, default=10000)
    p.add_argument('--resume', action='store_true')
    p.add_argument('--noisy-result', type=Path,
                   help='Reuse already evaluated Bayes predictions on the identical noisy test array')
    a = p.parse_args()
    assert 1 <= a.points <= 40 and 1 <= a.samples_per_point <= 10000
    a.output.mkdir(parents=True, exist_ok=a.resume)
    start = time.perf_counter()
    torch.set_num_threads(a.threads)
    omissions = load_neural_classes(a.source.resolve())
    source = a.source/'ml/bayes.py'
    spec = importlib.util.spec_from_file_location('author_noise_bayes', source)
    author = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(author)
    author.cumtrapz = cumulative_trapezoid
    raw = np.load(a.data)
    labels = np.load(a.labels)
    assert raw.shape == (40, 10000, 48) and labels.shape == (40,)
    clean_run = json.loads((a.clean_result/'run.json').read_text())
    hashes = {k: sha(getattr(a, k)) for k in ('data', 'labels')}
    assert all(clean_run['input_hashes'][k] == v for k, v in hashes.items())
    with np.load(a.clean_result/'predictions.npz') as z:
        clean_bayes = z['bayes_mean']
        np.testing.assert_array_equal(z['delta'], labels)
    # RandomState matches the author's np.random.seed(42); no per-point reset.
    noisy_input = a.condition in ('feature', 'adversarial')
    if noisy_input:
        rng = np.random.RandomState(42)
        x = (raw+rng.normal(0., .76, size=raw.shape)).clip(min=.001)
    else:
        x = raw
    # Author notebook converts the entire array to float32 before both methods.
    x = x.astype(np.float32)
    del raw
    selected = MODELS[a.condition]
    model_paths = {n: a.models_root/selected[n][0]/'models'/selected[n][1]/'artifacts/data/model.pth'
                   for n in ('single', 'ensemble')}
    models = {n: torch.load(path, map_location='cpu', weights_only=False).eval()
              for n, path in model_paths.items()}
    methods = ['single', 'ensemble', 'bayes_clean_500']
    if noisy_input:
        methods += ['bayes_noisy_100', 'bayes_noisy_500']
    identity = dict(condition=a.condition, points=a.points, samples_per_point=a.samples_per_point,
                    data_hashes=hashes, model_hashes={n: sha(v) for n, v in model_paths.items()},
                    clean_prediction_hash=sha(a.clean_result/'predictions.npz'),
                    source_hashes={n: sha(a.source/'ml'/n) for n in ['models.py', 'layers.py', 'bayes.py', 'data.py']},
                    noise_seed=42, feature_sigma=.76 if noisy_input else 0.,
                    training_label_sigma=.52 if a.condition == 'label' else 0.,
                    bayes_input='float32 notebook observations promoted to float64 for integration')
    cached_noisy = None
    if a.noisy_result:
        assert noisy_input, 'Noisy Bayes cache requires noisy test observations'
        cached_identity = json.loads((a.noisy_result/'identity.json').read_text())
        for name in ('data_hashes', 'clean_prediction_hash', 'source_hashes',
                     'noise_seed', 'feature_sigma', 'bayes_input'):
            assert cached_identity[name] == identity[name], f'Bayes cache mismatch: {name}'
        assert cached_identity['points'] >= a.points
        assert cached_identity['samples_per_point'] >= a.samples_per_point
        with np.load(a.noisy_result/'predictions.npz') as z:
            np.testing.assert_array_equal(z['delta'], labels[:cached_identity['points']])
            cached_noisy = {f'bayes_noisy_{n}_mean': z[f'bayes_noisy_{n}_mean']
                            for n in (100, 500)}
        identity['noisy_prediction_hash'] = sha(a.noisy_result/'predictions.npz')
    identity_path = a.output/'identity.json'
    if identity_path.exists():
        assert json.loads(identity_path.read_text()) == identity, 'Resume input/config mismatch'
    else:
        identity_path.write_text(json.dumps(identity, indent=2))
    comparisons = {}
    for size in (100, 500):
        probe = x[[0, 10, 20, 39], 0].astype(float)
        expected = np.array([author.get_estimates_Bayesian(t, nDeltaGrid=size, only_mean=True) for t in probe])
        actual = bayes_mean(author, probe, np.linspace(0, 5, size))
        np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-11)
        comparisons[f'author_grid_{size}_probe_max_abs'] = float(abs(actual-expected).max())
    records, point_arrays, times = [], [], {n: 0. for n in methods}
    for k, delta in enumerate(labels[:a.points]):
        path = a.output/f'point-{k:02d}.npz'
        meta = a.output/f'point-{k:02d}.json'
        if path.exists() and meta.exists():
            with np.load(path) as z:
                predictions = {n: z[n] for n in z.files}
            saved = json.loads(meta.read_text())
            point_times = saved['seconds']
        else:
            predictions = {'bayes_clean_500_mean': clean_bayes[k, :a.samples_per_point]}
            point_times = {n: 0. for n in methods}
            for n, model in models.items():
                begin = time.perf_counter()
                means, variances = [], []
                with torch.inference_mode():
                    for offset in range(0, a.samples_per_point, a.batch_size):
                        batch = torch.from_numpy(x[k, offset:min(a.samples_per_point, offset+a.batch_size)])
                        output = model(batch)
                        if n == 'ensemble':
                            mu, var = output
                            variances.append(var.numpy().ravel())
                        else:
                            mu = output
                        means.append(mu.numpy().ravel())
                predictions[n+'_mean'] = np.concatenate(means)
                if variances:
                    predictions['ensemble_predicted_variance'] = np.concatenate(variances)
                    assert np.all(predictions['ensemble_predicted_variance'] > 0)
                point_times[n] = time.perf_counter()-begin
            if cached_noisy is not None:
                predictions.update({n: v[k, :a.samples_per_point] for n, v in cached_noisy.items()})
            elif noisy_input:
                for size in (100, 500):
                    begin = time.perf_counter()
                    predictions[f'bayes_noisy_{size}_mean'] = np.concatenate([
                        bayes_mean(author, x[k, offset:min(a.samples_per_point, offset+a.batch_size)].astype(float),
                                   np.linspace(0, 5, size))
                        for offset in range(0, a.samples_per_point, a.batch_size)])
                    point_times[f'bayes_noisy_{size}'] = time.perf_counter()-begin
            assert all(np.isfinite(v).all() and len(v) == a.samples_per_point for v in predictions.values())
            # Partial writes never masquerade as a completed point.
            with (a.output/'point.tmp').open('wb') as f:
                np.savez_compressed(f, **predictions)
            (a.output/'point.tmp').replace(path)
            meta.write_text(json.dumps(dict(seconds=point_times), indent=2))
        for n in times:
            times[n] += point_times[n]
        point_arrays.append(predictions)
        row = dict(delta=float(delta), samples=a.samples_per_point,
                   methods=point_metrics(predictions, delta))
        records.append(row)
        print(json.dumps(row), flush=True)
        (a.output/'progress.json').write_text(json.dumps(dict(completed_points=k+1, records=records, seconds=times), indent=2))
    arrays = {n: np.stack([v[n] for v in point_arrays]) for n in point_arrays[0]}
    arrays['delta'] = labels[:a.points]
    np.savez_compressed(a.output/'predictions.npz', **arrays)
    summary = {n: dict(mean_point_rmse=float(np.mean([r['methods'][n]['rmse'] for r in records])),
                       global_rmse=float(np.sqrt(np.mean((arrays[n+'_mean']-arrays['delta'][:, None])**2))),
                       inference_seconds=times[n]) for n in methods}
    comparisons['ensemble_better_rmse_points'] = sum(r['methods']['ensemble']['rmse'] < r['methods']['single']['rmse'] for r in records)
    if noisy_input:
        diff = abs(arrays['bayes_noisy_100_mean']-arrays['bayes_noisy_500_mean'])
        comparisons.update(bayes_grid_mean_abs_difference=float(diff.mean()), bayes_grid_max_abs_difference=float(diff.max()))
    if a.points == 40 and a.samples_per_point == 10000:
        comparisons['local_minus_author_logged_rmse'] = {n: summary[n]['mean_point_rmse']-v for n, v in selected['logged'].items()}
    metrics = dict(primary_metric='Per-detuning RMSE, bias and empirical prediction variance; units gamma=1',
                   records=records, summary=summary, comparisons=comparisons,
                   author_logged_mean_point_rmse=selected['logged'], paper_reproduced=False,
                   completed_scope=('Fig.6 clean-trained single and adversarially trained ensemble on noisy original test trajectories; frozen inference only'
                                    if a.condition == 'adversarial' else
                                    'Released noise-trained weights, original independent test trajectories; frozen inference only'))
    (a.output/'metrics.json').write_text(json.dumps(metrics, indent=2))
    run = dict(status='passed', command=sys.argv, scope=metrics['completed_scope'], paper_reproduced=False,
               identity=identity, source_url='https://github.com/amanuelanteneh/ensemble-param-est',
               source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471',
               paper_version='https://arxiv.org/html/2509.10756v3',
               model_archive='https://doi.org/10.5281/zenodo.17014659',
               test_archive='https://doi.org/10.5281/zenodo.8305509',
               compatibility_omissions=omissions, training_performed=False,
               noisy_bayes_cache=str(a.noisy_result) if a.noisy_result else None,
               numpy=np.__version__, torch=torch.__version__, platform=platform.platform(),
               threads=a.threads, batch_size=a.batch_size,
               seconds_by_method=times, current_invocation_wall_seconds=time.perf_counter()-start,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),
               limitations=['Clean Bayes predictions reused; cached lookup time is not inference time',
                            'When noisy_bayes_cache is set, its zero seconds mean reused predictions, not free inference',
                            'Noisy Bayes uses noiseless likelihood as in author notebook',
                            'Author Fig.4 notebook uses 100 grid points; Appendix A states 500; both reported',
                            'Empirical prediction variance differs from ensemble predictive variance'])
    (a.output/'run.json').write_text(json.dumps(run, indent=2))
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
