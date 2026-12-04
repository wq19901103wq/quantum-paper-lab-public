"""Bounded exploration recovery from the archived Born-exact GHZ4 policy.

Only beta's Gaussian standard-deviation floor changes. Original reward and
physics remain fixed. Cross-evaluate frozen and trained weights with both
sampling rules to separate added noise from learning. This is a local
continuation study, not a from-scratch or full-budget paper reproduction.
"""
import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import time

from flax import serialization
import jax
import jax.numpy as jnp
import numpy as np

from diagnose_ghz_stagnation import replay_function, state_summary, policy_outputs, write_json
from measurement_feedback import Config, FeedbackModel
from measurement_ppo import PPO, PPOConfig

UPDATES, COUNT = 1000, 1000
TRAIN_SEEDS = (20261106, 20261107)
EVAL_SEEDS = (200042, 300042)
FLOORS = dict(normal=0., floor03=.3)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def change(left, right):
    difference = np.asarray(left, float) - np.asarray(right, float)
    return dict(mean=float(difference.mean()),
                se=float(difference.std(ddof=1) / np.sqrt(len(difference))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    settings = json.loads((args.source / 'settings.json').read_text())
    physical, algorithm = Config(**settings['physical']), PPOConfig(**settings['ppo'])
    assert physical.task == 'ghz4' and physical.measurement_rule == 'born_exact'
    assert algorithm.updates == 20000 and algorithm.feedback_std_floor == 0
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    paths = [args.source / n for n in ('settings.json', 'checkpoint.msgpack', 'evaluation.npz', 'progress.jsonl')]
    hashes = {str(path): digest(path) for path in paths}
    script_dir = Path(__file__).parent
    manifest = dict(status='running', paper_reproduced=False, command=sys.argv,
        created_at=datetime.now(timezone.utc).isoformat(), source_sha256=hashes,
        code_sha256={name: digest(script_dir / name) for name in
                     (Path(__file__).name, 'measurement_feedback.py', 'measurement_ppo.py', 'diagnose_ghz_stagnation.py')},
        versions={name: importlib.metadata.version(name) for name in ('jax', 'jaxlib', 'flax', 'optax', 'numpy')},
        physical=asdict(physical), base_ppo=asdict(algorithm), feedback_std_floors=FLOORS,
        continuation_updates=UPDATES, continuation_seeds=list(TRAIN_SEEDS),
        new_training_episodes=2 * len(TRAIN_SEEDS) * UPDATES * algorithm.envs,
        new_training_steps=2 * len(TRAIN_SEEDS) * UPDATES * algorithm.envs * physical.steps,
        evaluation_seeds=list(EVAL_SEEDS), evaluation_episodes_per_seed=COUNT,
        optimizer='Both arms: same archived final weights, fresh Adam/step0, LR5e-5 annealed over 20000 updates',
        reward='Original S10 terminal single-shot reward; no entropy bonus or reward changes',
        intervention='Hard std floor .3 on beta only, in BOTH sampling and likelihood; alpha untouched. Variance gradient zero below floor; means still learn.',
        rationale='.3 is a preset local scale, about 5-7 times archived beta std and below initial std~1; not a paper parameter; no sweep.',
        selection='All preset train seeds, final update1000 only, all test trajectories; no early stopping/model selection',
        primary='Fidelity and energy under each training arm sampling rule; compare floor03 vs normal for each continuation seed',
        secondary='Cross-evaluate every weight set under both rules; P0000/P1111/coherence and F>.500001 diagnose GHZ formation; fixed policies compared with paired test streams',
        uncertainty='Trajectory SE conditional on each trained policy; two continuation seeds share one trained starting policy, not independent full runs',
        scope='Local recovery from a collapsed final model. Cannot establish whether preventing early contraction would work, or exhaust exploration scales/budgets.',
        references=[
            dict(url='https://spinningup.openai.com/en/latest/algorithms/ppo.html', section='Exploration vs. Exploitation', use='PPO stochastic exploration can shrink and become trapped; motivation only'),
            dict(url='https://iclr-blog-track.github.io/2022/03/25/ppo-implementation-details/', use='Gaussian policy and unclipped-action likelihood; no new upstream code copied'),
            dict(url='https://github.com/luchris429/purejaxrl/tree/31756b197773a52db763fdbe6d635e4b46522a73', use='Existing local recurrent PPO implementation reused')])
    write_json(args.output / 'run.json', manifest)
    try:
        model = FeedbackModel(physical)
        trainers = {name: PPO(model, replace(algorithm, feedback_std_floor=floor)) for name, floor in FLOORS.items()}
        key, init_key = jax.random.split(jax.random.PRNGKey(settings['seed']))
        initial = trainers['normal'].initialize(init_key)
        source = serialization.from_bytes(dict(state=initial, key=key, completed=0, elapsed_seconds=0.),
                                          (args.source / 'checkpoint.msgpack').read_bytes())
        assert source['completed'] == 20000
        params = source['state'].params
        reproduced = jax.device_get(trainers['normal'].evaluate(params, jax.random.PRNGKey(100042), 1000))
        with np.load(args.source / 'evaluation.npz') as saved:
            for field, values in reproduced.items():
                np.testing.assert_array_equal(values, saved[field])
        manifest['archived_evaluation_exactly_reproduced'] = True
        write_json(args.output / 'run.json', manifest)
        replays = {seed: replay_function(model, seed, COUNT) for seed in EVAL_SEEDS}
        evaluations, summaries = {}, {}

        def evaluate(label, weights):
            directory = args.output / label
            directory.mkdir(exist_ok=True)
            evaluations[label], summaries[label] = {}, {}
            for rule, trainer in trainers.items():
                data, per_seed = [], {}
                for seed in EVAL_SEEDS:
                    values = jax.device_get(trainer.evaluate(weights, jax.random.PRNGKey(seed), COUNT))
                    psi, replay = jax.device_get(replays[seed](jnp.asarray(values['control'])))
                    for field in ('energy', 'fidelity', 'reward'):
                        np.testing.assert_allclose(replay[field], values[field], rtol=1e-6,
                                                   atol=0 if field == 'reward' else 5e-6)
                    np.savez_compressed(directory / f'{rule}-{seed}.npz', **values, terminal_state=psi)
                    item = state_summary(model, psi, replay)
                    f = values['fidelity'][-1].astype(float)
                    item.update(fidelity_mean=float(f.mean()), fidelity_se=float(f.std(ddof=1)/np.sqrt(len(f))),
                                fidelity_max=float(f.max()), above_half_count=int((f > .500001).sum()))
                    item['policy'] = policy_outputs(trainer, weights, seed, COUNT)
                    item['feedback_abs_mean'] = float(abs(values['control'][..., :4]).mean())
                    item['measurement_sum_median'] = float(np.median(values['control'][..., 4:].sum(-1)))
                    per_seed[str(seed)] = item
                    data.append((values, psi, replay))
                pooled = {k: np.concatenate([v[0][k] for v in data], axis=1) for k in data[0][0]}
                states = np.concatenate([v[1] for v in data])
                trajectory = {k: np.concatenate([v[2][k] for v in data], axis=1) for k in data[0][2]}
                item = state_summary(model, states, trajectory)
                f = pooled['fidelity'][-1].astype(float)
                item.update(fidelity_mean=float(f.mean()), fidelity_se=float(f.std(ddof=1)/np.sqrt(len(f))),
                            fidelity_max=float(f.max()), fidelity_quantiles=np.quantile(f, [0,.1,.5,.9,1]).tolist(),
                            above_half_count=int((f > .500001).sum()), above_half_strict_count=int((f > .5).sum()),
                            energy_mean=float(pooled['energy'][-1].astype(float).mean()), episodes=len(f))
                summaries[label][rule] = dict(pooled=item, per_seed=per_seed)
                evaluations[label][rule] = f
            write_json(directory / 'metrics.json', summaries[label])
            print(json.dumps(dict(evaluated=label, fidelity={r: s['pooled']['fidelity_mean'] for r,s in summaries[label].items()})), flush=True)

        evaluate('frozen', params)
        train_summaries = {}
        for seed in TRAIN_SEEDS:
            for arm, trainer in trainers.items():
                label = f'{arm}-{seed}'
                directory = args.output / label
                directory.mkdir()
                # Reinitialize BOTH optimizer and annealing step, reuse only weights.
                state = trainer.initialize(init_key).replace(params=params)
                assert int(state.step) == 0
                key, arm_start = jax.random.PRNGKey(seed), time.perf_counter()
                discoveries, maximum = 0, 0.
                for update in range(1, UPDATES+1):
                    state, key, stats = trainer.update(state, key)
                    stats = jax.device_get(stats)
                    if not all(np.isfinite(v).all() for v in stats.values()):
                        raise FloatingPointError('Nonfinite training statistic')
                    discoveries += int(stats['fidelity_above_half'])
                    maximum = max(maximum, float(stats['fidelity_max']))
                    if update == 1 or update % 50 == 0:
                        record = {k: np.asarray(v).tolist() for k,v in stats.items()}
                        record.update(update=update, elapsed_seconds=time.perf_counter()-arm_start,
                                      cumulative_above_half=discoveries, cumulative_fidelity_max=maximum)
                        with (directory / 'progress.jsonl').open('a') as stream:
                            stream.write(json.dumps(record)+'\n')
                        print(json.dumps(dict(arm=label, **record)), flush=True)
                    if update % 250 == 0:
                        (directory / 'checkpoint.msgpack').write_bytes(serialization.to_bytes(dict(state=state, key=key, completed=update)))
                train_summaries[label] = dict(completed=UPDATES, elapsed_seconds=time.perf_counter()-arm_start,
                    episodes=UPDATES*algorithm.envs, above_half_count=discoveries, fidelity_max=maximum)
                write_json(directory / 'training.json', train_summaries[label])
                evaluate(label, state.params)
        comparisons = dict(frozen_noise_effect=change(evaluations['frozen']['floor03'], evaluations['frozen']['normal']))
        for seed in TRAIN_SEEDS:
            normal, raised = f'normal-{seed}', f'floor03-{seed}'
            comparisons[str(seed)] = dict(
                native_floor_minus_normal=change(evaluations[raised]['floor03'], evaluations[normal]['normal']),
                common_normal_floor_minus_normal=change(evaluations[raised]['normal'], evaluations[normal]['normal']),
                common_floor_floor_minus_normal=change(evaluations[raised]['floor03'], evaluations[normal]['floor03']),
                floor_learning=change(evaluations[raised]['floor03'], evaluations['frozen']['floor03']),
                normal_learning=change(evaluations[normal]['normal'], evaluations['frozen']['normal']))
        write_json(args.output / 'comparison.json', dict(policies=summaries, training=train_summaries, comparisons=comparisons))
        manifest.update(status='passed', elapsed_seconds=time.perf_counter()-started,
                        source_files_unchanged=all(digest(path)==hashes[str(path)] for path in paths),
                        completed_updates=2*len(TRAIN_SEEDS)*UPDATES)
        assert manifest['source_files_unchanged']
        write_json(args.output / 'run.json', manifest)
        print(json.dumps(dict(status='passed', comparisons=comparisons)), flush=True)
    except BaseException as exc:
        manifest.update(status='failed', error=repr(exc), elapsed_seconds=time.perf_counter()-started)
        write_json(args.output / 'run.json', manifest)
        raise


if __name__ == '__main__':
    main()
