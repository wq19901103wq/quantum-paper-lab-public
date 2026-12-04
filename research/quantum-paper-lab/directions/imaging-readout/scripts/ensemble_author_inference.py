"""Evaluate released ensemble and single-network weights on released trajectories.

Loads neural classes directly from the author's source. Only unused PyMC/ArviZ
imports and BayesianInferenceModel are omitted, not replaced by mock models.
The default archive contains validation data, not the paper's 400k test set.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import math
import platform
import resource
import sys
import time
import types
from pathlib import Path

import numpy as np
import torch


def load_neural_classes(source):
    package = types.ModuleType('ml')
    package.__path__ = [str(source / 'ml')]
    sys.modules['ml'] = package
    path = source / 'ml/models.py'
    tree = ast.parse(path.read_text(), filename=str(path))
    omitted = []
    kept = []
    for node in tree.body:
        optional_import = isinstance(node, ast.Import) and any(
            a.name in ('arviz', 'pymc') for a in node.names)
        bayes_class = isinstance(node, ast.ClassDef) and node.name == 'BayesianInferenceModel'
        if optional_import or bayes_class:
            omitted.append(ast.get_source_segment(path.read_text(), node).splitlines()[0])
        else:
            kept.append(node)
    assert len(omitted) == 3, omitted
    tree.body = kept
    module = types.ModuleType('ml.models')
    module.__file__ = str(path)
    sys.modules['ml.models'] = module
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    return omitted


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--labels', type=Path, required=True)
    parser.add_argument('--ensemble', type=Path, required=True)
    parser.add_argument('--single', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--batch-size', type=int, default=128)
    parser.add_argument('--threads', type=int, default=2)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.perf_counter()
    torch.set_num_threads(args.threads)
    omissions = load_neural_classes(args.source.resolve())
    x = torch.tensor(np.load(args.data), dtype=torch.float32)
    y = np.load(args.labels).reshape(-1)
    assert x.shape == (len(y), 48)
    records, arrays = [], {'labels': y}
    for name in ('single', 'ensemble'):
        # Explicitly deserialize the published author object, not a guessed architecture.
        model = torch.load(getattr(args, name), map_location='cpu', weights_only=False).eval()
        mu, var = [], []
        begin = time.perf_counter()
        with torch.inference_mode():
            for offset in range(0, len(y), args.batch_size):
                out = model(x[offset:offset+args.batch_size])
                if name == 'ensemble':
                    means, variances = out
                    var.append(variances.numpy().reshape(-1))
                else:
                    means = out
                mu.append(means.numpy().reshape(-1))
        means = np.concatenate(mu).astype(float)
        assert means.shape == y.shape and np.isfinite(means).all()
        error = means - y
        arrays[name+'_mean'] = means
        result = dict(method=name, samples=len(y), rmse=float(np.sqrt(np.mean(error**2))),
                      bias=float(error.mean()), inference_seconds=time.perf_counter()-begin,
                      parameters=sum(p.numel() for p in model.parameters()),
                      checkpoint_sha256=sha(getattr(args, name)))
        if name == 'ensemble':
            variance = np.concatenate(var).astype(float)
            assert np.isfinite(variance).all() and np.all(variance > 0)
            arrays['ensemble_variance'] = variance
            result.update(components=len(model.models),
                gaussian_nll=float(np.mean(.5*(np.log(2*math.pi*variance)+error**2/variance))),
                coverage_1sigma=float(np.mean(abs(error)<=np.sqrt(variance))),
                coverage_95=float(np.mean(abs(error)<=1.95996398454*np.sqrt(variance))))
        records.append(result)
        print(json.dumps(result), flush=True)
    rng = np.random.default_rng(20261102)
    deltas = []
    for _ in range(2000):
        idx = rng.integers(len(y), size=len(y))
        deltas.append(np.sqrt(np.mean((arrays['ensemble_mean'][idx]-y[idx])**2))
                      - np.sqrt(np.mean((arrays['single_mean'][idx]-y[idx])**2)))
    metrics = dict(records=records, paired_rmse_difference_bootstrap95=np.quantile(deltas,[.025,.975]).tolist(),
                   bootstrap_seed=20261102, bootstrap_samples=2000,
                   primary_metric='RMSE of detuning in units of gamma; global validation distribution',
                   paper_test_comparison=False,
                   interval_scope='validation sampling only; does not include training or model-selection variation')
    np.savez_compressed(args.output/'predictions.npz', **arrays)
    (args.output/'metrics.json').write_text(json.dumps(metrics, indent=2))
    run = dict(status='passed', command=sys.argv, paper_reproduced=False,
               source_commit='b1affcb7c6033c2c6a18d5e772130c730afae471',
               source_url='https://github.com/amanuelanteneh/ensemble-param-est',
               archive='https://doi.org/10.5281/zenodo.17014659',
               source_hashes={s:sha(args.source/'ml'/s) for s in ['models.py','layers.py']},
               compatibility_omissions=omissions, numpy=np.__version__, torch=torch.__version__,
               platform=platform.platform(), batch_size=args.batch_size, threads=args.threads,
               data_sha256=sha(args.data), labels_sha256=sha(args.labels),
               data_shape=list(x.shape), label_range=[float(y.min()),float(y.max())],
               validation_used_for_model_selection=True, training_performed=False,
               scope='author validation set inference; not held-out 40-detuning by 10000 paper test',
               wall_seconds=time.perf_counter()-start,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))
    (args.output/'run.json').write_text(json.dumps(run, indent=2))


if __name__ == '__main__':
    main()
