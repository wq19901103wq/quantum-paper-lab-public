"""SNAP knowledge distillation from the trained MoE teacher to MLP students.

Reconstructs Sec. 2.2.4 of arXiv:2506.03323v1: sample 10,000 linearly spaced
angles from the teacher, train an MLP on those coefficients, and compare with
an MLP of the same size trained on the original smoothed labels. Both use the
same 50-epoch MSE budget; physical fine-tuning is not included in either arm.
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
from qudit_snap_learning import PulseNetwork, evaluate_coefficients, atomic_npz


def train(widths, x, y, dev_x, dev_y, seed, epochs, batch, *, model=None):
    """MSE training with the paper's decaying schedule; select on development loss."""
    if model is None:
        model = PulseNetwork(tuple(widths), kind='mlp')
    params = model.init(jax.random.PRNGKey(seed), jnp.zeros((1, 1)))
    center = jnp.asarray(y.mean(axis=0))
    scale = jnp.maximum(jnp.sqrt(jnp.mean((y - center) ** 2)), 1e-8)
    yn, dev_yn = (y - center) / scale, (dev_y - center) / scale
    steps = epochs * (len(x) // batch)
    schedule = optax.exponential_decay(1e-3, max(steps - 1, 1), .01)
    optimizer = optax.adam(schedule)
    state = optimizer.init(params)
    rng = np.random.default_rng(seed + 1)
    best, best_dev = params, float('inf')

    @jax.jit
    def objective(p, xb, yb):
        return jnp.mean((model.apply(p, xb) - yb) ** 2)

    @jax.jit
    def step(p, s, xb, yb):
        loss, grad = jax.value_and_grad(objective)(p, xb, yb)
        updates, s = optimizer.update(grad, s, p)
        return optax.apply_updates(p, updates), s, loss

    for _ in range(epochs):
        order = rng.permutation(len(x))
        for start in range(0, len(x) - batch + 1, batch):
            index = order[start:start + batch]
            params, state, _ = step(params, state, x[index], yn[index])
        dev = float(jnp.mean((model.apply(params, dev_x) - dev_yn) ** 2))
        if dev < best_dev:
            best, best_dev = params, dev
    return model, best, center, scale, best_dev


def evaluation(model, params, center, scale, angles, config):
    theta = np.asarray(model.apply(params, jnp.asarray(angles / np.pi)[:, None])) * scale + center
    summary, arrays = evaluate_coefficients(theta, angles, config)
    return theta, summary, arrays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--teacher-run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--widths', type=int, nargs='+', action='append', required=True,
                        help='repeat for each student, e.g. --widths 16 16 --widths 64 64')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--batch', type=int, default=32)
    parser.add_argument('--seed', type=int, default=20261102)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output must not exist')
    args.output.mkdir(parents=True)
    started = time.perf_counter()

    run = json.loads((args.teacher_run / 'run.json').read_text())
    config = Config(**run['physical_config'])
    with np.load(args.teacher_run / 'dataset.npz', allow_pickle=False) as data:
        angles, smoothed = data['angles'], data['smoothed']
        train_idx, dev_idx, test_idx = data['train'], data['dev'], data['test']
    with np.load(args.teacher_run / 'moe' / 'normalization.npz', allow_pickle=False) as norm:
        center, scale = norm['center'], norm['scale']
    teacher = PulseNetwork((16, 16), kind='moe', experts=5)
    teacher_params = serialization.from_bytes(
        teacher.init(jax.random.PRNGKey(0), jnp.zeros((1, 1))),
        (args.teacher_run / 'moe' / 'model.msgpack').read_bytes())

    kd_angles = np.linspace(-np.pi, np.pi, 10000, endpoint=False)
    teacher_theta = np.asarray(
        teacher.apply(teacher_params, jnp.asarray(kd_angles / np.pi)[:, None])) * scale + center
    order = np.random.default_rng(args.seed).permutation(len(kd_angles))
    kd_train, kd_dev = order[:8000], order[8000:9000]

    results = []
    for widths in args.widths:
        tick = time.perf_counter()
        student, student_params, student_center, student_scale, student_dev = train(
            widths, jnp.asarray(kd_angles[kd_train] / np.pi)[:, None],
            jnp.asarray(teacher_theta[kd_train]), jnp.asarray(kd_angles[kd_dev] / np.pi)[:, None],
            jnp.asarray(teacher_theta[kd_dev]), args.seed, args.epochs, args.batch)
        kd_theta, kd_summary, kd_arrays = evaluation(
            student, student_params, student_center, student_scale, angles[test_idx], config)
        baseline, baseline_params, baseline_center, baseline_scale, baseline_dev = train(
            widths, jnp.asarray(angles[train_idx] / np.pi)[:, None],
            jnp.asarray(smoothed[train_idx]), jnp.asarray(angles[dev_idx] / np.pi)[:, None],
            jnp.asarray(smoothed[dev_idx]), args.seed, args.epochs, args.batch)
        base_theta, base_summary, base_arrays = evaluation(
            baseline, baseline_params, baseline_center, baseline_scale, angles[test_idx], config)
        atomic_npz(args.output / f'kd-{"x".join(map(str, widths))}.npz',
                   angles=angles[test_idx], coefficients=kd_theta, **kd_arrays)
        atomic_npz(args.output / f'baseline-{"x".join(map(str, widths))}.npz',
                   angles=angles[test_idx], coefficients=base_theta, **base_arrays)
        parameters = sum(x.size for x in jax.tree_util.tree_leaves(student_params))
        results.append(dict(
            widths=widths, parameters=parameters,
            kd=dict(dev_mse=student_dev, test=kd_summary),
            baseline=dict(dev_mse=baseline_dev, test=base_summary),
            seconds=time.perf_counter() - tick))
        print(json.dumps({'widths': widths, 'parameters': parameters,
                          'kd_mean': kd_summary['squared_trace_infidelity']['mean'],
                          'baseline_mean': base_summary['squared_trace_infidelity']['mean']}), flush=True)

    output = dict(
        scope='SNAP MoE-to-MLP knowledge distillation; local architecture set and split, 50 epochs, no physical fine-tuning',
        command=sys.argv,
        versions=dict(python=platform.python_version(), jax=jax.__version__, flax=__import__('flax').__version__,
                      numpy=np.__version__, optax=optax.__version__),
        teacher_run=str(args.teacher_run),
        teacher_model_sha256=hashlib.sha256((args.teacher_run / 'moe' / 'model.msgpack').read_bytes()).hexdigest(),
        kd_angles=dict(count=len(kd_angles), spacing='uniform half-open [-pi, pi)', train=len(kd_train), dev=len(kd_dev)),
        baseline_split=dict(train=len(train_idx), dev=len(dev_idx), test=len(test_idx)),
        epochs=args.epochs, batch=args.batch, seed=args.seed,
        results=results, seconds=time.perf_counter() - started,
        peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if platform.system() == 'Darwin' else 1024),
        note='Both arms use the same supervised budget; the existing 10-round fine-tuned MLP is a separate reference.')
    save_json(args.output / 'metrics.json', output)


if __name__ == '__main__':
    main()
