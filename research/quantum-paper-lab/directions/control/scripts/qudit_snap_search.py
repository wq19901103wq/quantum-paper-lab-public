"""Reduced SNAP MLP architecture search on the 10,000-label data set.

The paper searches 100 random MLP configurations and fine-tunes 11 Pareto
points. This local run trains a smaller generated set with the same 50-epoch
MSE budget and reports the supervised physical metrics; it does not claim the
paper's architecture distribution or its 10-round fine-tuning.
"""
import argparse
import hashlib
import json
import math
import platform
import resource
import sys
import time
from pathlib import Path

import jax
import jax.numpy as jnp
import numpy as np

from qudit_snap import Config, save_json
from qudit_snap_distill import train, evaluation
from qudit_snap_learning import PulseNetwork, atomic_npz


def configurations(count, seed):
    """Depths 1-3 and log-spaced widths; duplicates removed, then filled."""
    rng = np.random.default_rng(seed)
    widths = np.array([8, 12, 16, 24, 32, 48, 64, 96])
    seen, result = set(), []
    while len(result) < count:
        depth = int(rng.integers(1, 4))
        chosen = tuple(int(w) for w in rng.choice(widths, size=depth, replace=True))
        if chosen in seen:
            continue
        seen.add(chosen)
        result.append(chosen)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True, help='10,000-label run directory')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--configs', type=int, default=16)
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--batch', type=int, default=32)
    parser.add_argument('--seed', type=int, default=20261102)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output must not exist')
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    run = json.loads((args.data / 'run.json').read_text())
    config = Config(**run['physical_config'])
    with np.load(args.data / 'dataset.npz', allow_pickle=False) as data:
        angles = data['angles']
        smoothed = data['smoothed']
        train_idx, dev_idx, test_idx = data['train'], data['dev'], data['test']

    records = []
    for index, widths in enumerate(configurations(args.configs, args.seed)):
        model = PulseNetwork(widths, kind='mlp')
        parameters = sum(x.size for x in jax.tree_util.tree_leaves(
            model.init(jax.random.PRNGKey(0), jnp.zeros((1, 1)))))
        tick = time.perf_counter()
        trained, params, center, scale, dev_mse = train(
            widths, jnp.asarray(angles[train_idx] / np.pi)[:, None],
            jnp.asarray(smoothed[train_idx]), jnp.asarray(angles[dev_idx] / np.pi)[:, None],
            jnp.asarray(smoothed[dev_idx]), args.seed + index, args.epochs, args.batch)
        theta, summary, arrays = evaluation(
            trained, params, center, scale, angles[test_idx], config)
        atomic_npz(args.output / f'config-{index:03d}.npz',
                   angles=angles[test_idx], coefficients=theta, **arrays)
        record = dict(index=index, widths=list(widths), parameters=parameters,
                      dev_mse=dev_mse, test=summary, seconds=time.perf_counter() - tick)
        records.append(record)
        print(json.dumps({'index': index, 'widths': list(widths), 'parameters': parameters,
                          'dev_mse': dev_mse,
                          'mean': summary['squared_trace_infidelity']['mean']}), flush=True)

    frontier = []
    for record in sorted(records, key=lambda r: r['parameters']):
        value = record['test']['squared_trace_infidelity']['mean']
        if not frontier or value < frontier[-1]['mean']:
            frontier.append(dict(index=record['index'], parameters=record['parameters'], mean=value))
    best_mean = min(records, key=lambda r: r['test']['squared_trace_infidelity']['mean'])
    best_dev = min(records, key=lambda r: r['dev_mse'])
    output = dict(
        scope='Reduced local SNAP MLP architecture search; generated widths, 50 epochs MSE, no fine-tuning',
        command=sys.argv,
        versions=dict(python=platform.python_version(), jax=jax.__version__, flax=__import__('flax').__version__,
                      numpy=np.__version__),
        configurations=args.configs, epochs=args.epochs, batch=args.batch, seed=args.seed,
        dataset_sha256=hashlib.sha256((args.data / 'dataset.npz').read_bytes()).hexdigest(),
        split=dict(train=len(train_idx), dev=len(dev_idx), test=len(test_idx)),
        records=records, pareto_frontier=frontier,
        best_mean=dict(index=best_mean['index'], parameters=best_mean['parameters'],
                       mean=best_mean['test']['squared_trace_infidelity']['mean']),
        best_dev=dict(index=best_dev['index'], parameters=best_dev['parameters'], dev_mse=best_dev['dev_mse']),
        seconds=time.perf_counter() - started,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if platform.system() == 'Darwin' else 1024),
        note='No fine-tuning and no paper architecture distribution; compare only within this local search.')
    save_json(args.output / 'metrics.json', output)


if __name__ == '__main__':
    main()
