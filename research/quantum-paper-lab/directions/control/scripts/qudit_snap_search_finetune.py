"""Fine-tune selected SNAP MLP configurations from the reduced architecture search.

Select widths by development MSE, retrain with the same seeds, and apply ten
rounds of physical fine-tuning. Historical test angles are reported separately
from fresh fixed-seed angles that never select widths, epochs, or rounds.
"""
import argparse
import hashlib
import json
import platform
import resource
import sys
import time
from pathlib import Path

import jax
import jax.numpy as jnp
from flax import serialization
import numpy as np
import optax

from qudit_snap import Config, save_json
from qudit_snap_distill import train, evaluation
from qudit_snap_learning import (atomic_npz, physical_functions,
                                 sampling_weights)


def select_records(records, count):
    """Choose configurations using development MSE only, never test physics."""
    if not 1 <= count <= len(records):
        raise ValueError('count must be between one and the number of configurations')
    return sorted(records, key=lambda r: (r['dev_mse'], r['index']))[:count]


def pareto_frontier(records):
    """Return the (parameters, development MSE) Pareto frontier in parameter order."""
    frontier = []
    for record in sorted(records, key=lambda r: (r['parameters'], r['dev_mse'], r['index'])):
        if not frontier or record['dev_mse'] < frontier[-1]['dev_mse']:
            frontier.append(record)
    return frontier


def select_pareto_records(records, count):
    """Pick up to `count` evenly spaced configurations along the development Pareto frontier."""
    frontier = pareto_frontier(records)
    if count < 1:
        raise ValueError('count must be positive')
    if count >= len(frontier):
        return frontier
    positions = sorted({round(i * (len(frontier) - 1) / (count - 1)) for i in range(count)})
    return [frontier[i] for i in positions]


def fine_tune(model, params, center, scale, config, seed, rounds, batches, pool_size, *, on_round=None):
    loss, _ = physical_functions(config)

    def physical_single(p, angle):
        theta = model.apply(p, (angle / np.pi).reshape(1, 1))[0] * scale + center
        return loss(theta, angle)

    single_gradient = jax.value_and_grad(physical_single)
    optimizer = optax.adam(1e-3)

    @jax.jit
    def fine_step(p, state, angles):
        zeros = jax.tree_util.tree_map(jnp.zeros_like, p)
        (value, gradient), _ = jax.lax.scan(
            lambda carry, angle: (
                (carry[0] + physical_single(p, angle),
                 jax.tree_util.tree_map(jnp.add, carry[1], single_gradient(p, angle)[1])), None),
            (jnp.array(0.), zeros), angles)
        gradient = jax.tree_util.tree_map(lambda g: g / len(angles), gradient)
        updates, state = optimizer.update(gradient, state, p)
        return optax.apply_updates(p, updates), state, value / len(angles)

    pool = np.random.default_rng(seed + 2).uniform(-np.pi, np.pi, pool_size)
    pool_loss = jax.jit(lambda p, angles: jax.lax.map(lambda a: physical_single(p, a), angles))
    rng = np.random.default_rng(seed + 3)
    state = optimizer.init(params)
    history = []
    for round_index in range(rounds):
        errors = np.asarray(pool_loss(params, jnp.asarray(pool)))
        weights = sampling_weights(errors, round_index, rounds)
        selected = rng.choice(len(pool), size=(batches, 16), p=weights)
        values = []
        for batch in selected:
            params, state, value = fine_step(params, state, jnp.asarray(pool[batch]))
            values.append(float(value))
        history.append(dict(round=round_index + 1, pool_mean=float(errors.mean()),
                            pool_max=float(errors.max()), batch_mean=float(np.mean(values))))
        if on_round is not None:
            on_round(round_index + 1, params)
    return params, history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--search', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--count', type=int, default=3)
    parser.add_argument('--pareto', action='store_true',
                        help='select evenly spaced points on the (parameters, dev MSE) Pareto frontier')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--batch', type=int, default=32)
    parser.add_argument('--rounds', type=int, default=10)
    parser.add_argument('--batches', type=int, default=25)
    parser.add_argument('--pool-size', type=int, default=512)
    parser.add_argument('--seed', type=int, default=20261102)
    parser.add_argument('--final-count', type=int, default=1000)
    parser.add_argument('--final-seed', type=int, default=20261103)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output must not exist')
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    run = json.loads((args.data / 'run.json').read_text())
    config = Config(**run['physical_config'])
    with np.load(args.data / 'dataset.npz', allow_pickle=False) as data:
        angles, smoothed = data['angles'], data['smoothed']
        train_idx, dev_idx, test_idx = data['train'], data['dev'], data['test']
    search = json.loads((args.search / 'metrics.json').read_text())
    dataset_hash = hashlib.sha256((args.data / 'dataset.npz').read_bytes()).hexdigest()
    if dataset_hash != search['dataset_sha256']:
        raise ValueError('Search and fine-tuning must use the same dataset')
    if (args.seed, args.epochs, args.batch) != (search['seed'], search['epochs'], search['batch']):
        raise ValueError('Retraining seed, epochs, and batch must match the search')
    if args.final_count < 1:
        parser.error('final-count must be positive')
    selected = select_pareto_records(search['records'], args.count) if args.pareto else select_records(search['records'], args.count)
    final_angles = np.random.default_rng(args.final_seed).uniform(-np.pi, np.pi, args.final_count)
    pool_angles = np.random.default_rng(args.seed + 2).uniform(-np.pi, np.pi, args.pool_size)
    if np.intersect1d(final_angles, np.concatenate((angles, pool_angles))).size:
        raise ValueError('Final angles overlap the original data or fine-tuning pool')
    atomic_npz(args.output / 'final-angles.npz', angles=final_angles)
    protocol = dict(status='running', paper_reproduced=False, command=sys.argv,
                    scope='Development-selected reduced SNAP search with fresh final angles',
                    physical_config=run['physical_config'], dataset_sha256=dataset_hash,
                    selection=('evenly spaced development Pareto frontier; fixed final fine-tuning round'
                               if args.pareto else 'lowest development MSE; fixed final fine-tuning round'),
                    selected_indices=[r['index'] for r in selected],
                    historical_test_count=len(test_idx), final_count=args.final_count,
                    final_seed=args.final_seed, final_distribution='uniform(-pi, pi)',
                    final_angles_sha256=hashlib.sha256(final_angles.tobytes()).hexdigest())
    save_json(args.output / 'run.json', protocol)

    results = []
    for record in selected:
        index, widths = record['index'], tuple(record['widths'])
        tick = time.perf_counter()
        model, params, center, scale, dev_mse = train(
            widths, jnp.asarray(angles[train_idx] / np.pi)[:, None],
            jnp.asarray(smoothed[train_idx]), jnp.asarray(angles[dev_idx] / np.pi)[:, None],
            jnp.asarray(smoothed[dev_idx]), args.seed + index, args.epochs, args.batch)
        _, before, _ = evaluation(model, params, center, scale, angles[test_idx], config)
        _, final_before, _ = evaluation(model, params, center, scale, final_angles, config)
        params, history = fine_tune(model, params, center, scale, config, args.seed,
                                    args.rounds, args.batches, args.pool_size)
        theta, final, arrays = evaluation(model, params, center, scale, angles[test_idx], config)
        atomic_npz(args.output / f'config-{index:03d}-finetuned.npz',
                   angles=angles[test_idx], coefficients=theta, **arrays)
        theta, final_holdout, arrays = evaluation(model, params, center, scale, final_angles, config)
        atomic_npz(args.output / f'config-{index:03d}-final.npz',
                   angles=final_angles, coefficients=theta, **arrays)
        (args.output / f'config-{index:03d}-model.msgpack').write_bytes(serialization.to_bytes(params))
        atomic_npz(args.output / f'config-{index:03d}-normalization.npz', center=center, scale=scale)
        results.append(dict(index=index, widths=list(widths),
                            parameters=record['parameters'], dev_mse=dev_mse,
                            before=before, final=final, final_before=final_before,
                            final_holdout=final_holdout, history=history,
                            seconds=time.perf_counter() - tick))
        print(json.dumps({'index': index, 'widths': list(widths),
                          'before_mean': before['squared_trace_infidelity']['mean'],
                          'final_mean': final['squared_trace_infidelity']['mean'],
                          'final_max': final['squared_trace_infidelity']['maximum'],
                          'holdout_mean': final_holdout['squared_trace_infidelity']['mean']}), flush=True)

    output = dict(
        scope='Retrain selected reduced-search MLP widths and run 10-round physical fine-tuning',
        command=sys.argv,
        versions=dict(python=platform.python_version(), jax=jax.__version__, flax=__import__('flax').__version__,
                      numpy=np.__version__, optax=optax.__version__),
        search_run=str(args.search),
        search_metrics_sha256=hashlib.sha256((args.search / 'metrics.json').read_bytes()).hexdigest(),
        epochs=args.epochs, rounds=args.rounds, batches_per_round=args.batches, pool_size=args.pool_size,
        seed=args.seed, selection=protocol['selection'],
        evaluation_sets=dict(before='historical test, before fine-tuning',
                             final='historical test, after fine-tuning',
                             final_before='fresh final angles, before fine-tuning',
                             final_holdout='fresh final angles, after fine-tuning'),
        final_count=args.final_count, final_seed=args.final_seed,
        results=results, seconds=time.perf_counter() - started,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if platform.system() == 'Darwin' else 1024),
        note='Local reduced search, not the paper 100-config/11-Pareto search. Supervised training uses smoothed labels; fine-tuning minimizes physical infidelity without labels. Final angles never select models.')
    save_json(args.output / 'metrics.json', output)
    protocol.update(status='passed', exit_code=0)
    save_json(args.output / 'run.json', protocol)


if __name__ == '__main__':
    main()
