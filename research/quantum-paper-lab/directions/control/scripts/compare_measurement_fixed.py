"""Evaluate Wu's U=0 analytic direction in an existing Nie PPO environment.

Reuse the saved PPO tests; no training or test-based parameter selection. The
three scales were used in the earlier fixed-feedback run. The primary comparison
shares PPO's executed action bounds; unbounded feedback is a separate sensitivity
calculation. Both retain PPO's alpha=0 first measurement and PRNG split order.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import sys
import time

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
                 'VECLIB_MAXIMUM_THREADS'):
    os.environ.setdefault(variable, '1')

import jax
import jax.numpy as jnp
import numpy as np

from measurement_feedback import Config, FeedbackModel, bhm_operators
from measurement_fixed_feedback import analytic_reference


def fixed_action(theta, obs, bounded):
    """Wu orders theta=(alpha[4], beta[2]); PPO executes (record*beta, alpha)."""
    beta = obs[:, -1, None] * theta[None, 4:]
    alpha = jnp.broadcast_to(theta[:4], (len(obs), 4))
    raw = jnp.concatenate([beta, alpha], axis=-1)
    return (jnp.clip(raw, -5., 5.) if bounded else raw), raw


def fixed_rollout(model, theta, key, count, bounded=True):
    """Same reset, measurement, unitary and reward calls as PPO.rollout."""
    key, reset_key = jax.random.split(key)
    psi, obs = model.reset(reset_key, count)
    starts = jnp.argmax(jnp.abs(psi), axis=-1)

    def advance(carry, t):
        psi, obs, rng = carry
        # Keep the unused policy-action key so innovations align with PPO tests.
        rng, _, dynamics_key = jax.random.split(rng, 3)
        action, raw = fixed_action(theta, obs, bounded)
        psi, next_obs, reward, energy, fidelity = model.step(
            psi, action, dynamics_key, t == model.config.steps - 1)
        return (psi, next_obs, rng), dict(energy=energy, fidelity=fidelity,
            reward=reward, control=action, raw_control=raw, obs=obs)

    _, arrays = jax.lax.scan(advance, (psi, obs, key), jnp.arange(model.config.steps))
    return dict(**arrays, initial_fock_indices=starts)


def summarize(arrays):
    result = dict(episodes=arrays['energy'].shape[1])
    for key in ('energy', 'fidelity'):
        values = np.asarray(arrays[key][-1], dtype=np.float64)
        result[f'final_{key}_mean'] = float(values.mean())
        result[f'final_{key}_sd'] = float(values.std(ddof=1))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trained-run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source, output = args.trained_run.resolve(), args.output.resolve()
    previous = json.loads((source / 'run.json').read_text())
    settings = json.loads((source / 'settings.json').read_text())
    if previous['status'] != 'passed' or previous['completed_updates'] != settings['ppo']['updates']:
        raise ValueError('Requires completed training and final evaluation')
    physical = Config(**settings['physical'])
    if physical.task != 'bhm' or physical.interaction != 0 or physical.periodic:
        raise ValueError('This comparison is restricted to the current open-boundary BHM U=0 batch')
    if settings['ppo']['action_rule'] != 'mean_clip':
        raise ValueError('Requires the current executed-clip action convention')
    count, seed = settings['eval_episodes'], settings['seed'] + 100000
    model = FeedbackModel(physical)
    basis, _, kinetic, potential, feedback = bhm_operators(interaction=0.)
    values, vectors = np.linalg.eigh(kinetic + potential)
    analytic = analytic_reference(basis, feedback, vectors[:, 0], physical.strength, 0.)
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    code = Path(__file__).parent
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    run = dict(status='running', paper_reproduced=False, command=sys.argv,
        started_at=datetime.now(timezone.utc).isoformat(), source_run=str(source),
        source_hashes={name: digest(source / name) for name in
            ('settings.json', 'run.json', 'checkpoint.msgpack', 'initial.npz', 'evaluation.npz', 'zero_feedback.npz')},
        code_hashes={name: digest(code / name) for name in
            ('compare_measurement_fixed.py', 'measurement_feedback.py', 'measurement_fixed_feedback.py', 'measurement_ppo.py')},
        versions={name: importlib.metadata.version(name) for name in ('numpy', 'scipy', 'jax', 'jaxlib')},
        training_performed=False, new_policy_updates=0, source_settings=settings,
        eval_seed=seed, episodes_per_case=count, analytic=analytic, scales=[.25, 1., 4.],
        modes=['bounded', 'unbounded'],
        selection='all preset scales reported; no tuning, checkpoint selection or trajectory postselection',
        scope='Wu U=0 beta1=0 analytic direction evaluated in the completed local PPO environment',
        local_choices=['unit Euclidean theta norm before scaling; author absolute scale unavailable',
            'first measurement alpha=0, as in saved PPO evaluation, then fixed alpha',
            'bounded main comparison clips actual record*beta and alpha to [-5,5]',
            'unbounded sensitivity removes that clip; it does not share PPO action bounds',
            'identical reset and dynamics PRNG keys; records differ as quantum states differ'],
        sources=['https://arxiv.org/html/2212.02336v2',
            'https://doi.org/10.1088/0256-307X/43/11/110602',
            'https://cpl.iphy.ac.cn/fileCPL/journal/article/cpl/newcreate/da4955dc-5a84-4dea-a3c5-6b668b334136.pdf'])
    write_json = lambda name, data: (output / name).write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')
    # Record the complete protocol before reading test outcomes or evaluating scales.
    write_json('run.json', run)
    saved = {}
    for label, name in [('ppo_final', 'evaluation'), ('initial_policy', 'initial'),
                        ('zero_feedback_local', 'zero_feedback')]:
        with np.load(source / f'{name}.npz', allow_pickle=False) as archive:
            saved[label] = dict(archive)
        assert saved[label]['energy'].shape == (physical.steps, count)

    evaluate = jax.jit(lambda theta, bounded: fixed_rollout(
        model, theta, jax.random.PRNGKey(seed), count, bounded), static_argnums=(1,))
    zero = jax.device_get(evaluate(jnp.zeros(6), True))
    replay_error = {}
    for key in ('energy', 'fidelity', 'reward', 'control'):
        replay_error[key] = float(np.max(np.abs(zero[key] - saved['zero_feedback_local'][key])))
        np.testing.assert_allclose(zero[key], saved['zero_feedback_local'][key], rtol=0, atol=3e-5)
    np.savez_compressed(output / 'zero-replay.npz', **zero)
    rows = []
    for bounded, mode in [(True, 'bounded'), (False, 'unbounded')]:
        for scale in run['scales']:
            theta = np.asarray(analytic['theta']) * scale
            arrays = jax.device_get(evaluate(jnp.asarray(theta, jnp.float32), bounded))
            assert all(np.isfinite(v).all() for v in arrays.values())
            np.testing.assert_array_equal(arrays['initial_fock_indices'], zero['initial_fock_indices'])
            filename = f'{mode}-scale{scale:g}.npz'
            np.savez_compressed(output / filename, **arrays)
            exceed = np.abs(arrays['raw_control']) > 5
            row = dict(mode=mode, scale=scale, theta_alpha_then_beta=theta.tolist(), file=filename,
                **summarize(arrays), raw_beta_exceed_fraction=float(exceed[:, :, :2].mean()),
                raw_alpha_exceed_fraction=float(exceed[:, :, 2:].mean()),
                steps_with_any_exceed_fraction=float(exceed.any(-1).mean()))
            rows.append(row)
            print(json.dumps(row), flush=True)
    metrics = dict(paper_reproduced=False, ground_energy=float(values[0]),
        primary_metric='final energy mean and trajectory sample SD',
        supplementary_metric='ground-state fidelity mean and trajectory sample SD',
        reused={key: summarize(arrays) for key, arrays in saved.items()}, fixed=rows,
        zero_replay_max_abs_error=replay_error, new_fixed_trajectory_evaluations=6*count,
        zero_replay_trajectory_evaluations=count,
        limitations=['one PPO training seed; fixed scales not author-selected parameters',
            'alpha=0 first measurement changes Wu original startup',
            'bounded fixed feedback changes Wu original unbounded record multiplier',
            'no Wu BO training or reproduction of the claimed gammaT>3 convergence time',
            'ensemble=32, initial-state mixture and action convention remain unresolved'])
    write_json('metrics.json', metrics)
    run.update(status='passed', exit_code=0, completed_at=datetime.now(timezone.utc).isoformat(),
               elapsed_seconds=time.perf_counter()-started,
               peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    write_json('run.json', run)


if __name__ == '__main__':
    main()
