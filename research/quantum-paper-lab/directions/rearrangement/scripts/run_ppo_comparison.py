"""Continue an existing SB3 model and compare the 1D paper's metrics explicitly.

No author model, A* source or original test seeds are available. Assignment
uses SciPy and respects Algorithm 1; it is a separate traditional baseline.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
import numpy as np
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor
from ppo_environment import Rearrangement1D
from paper_1d import assignment_plan, evaluate_episode, sha256, summarize, seeded_inputs
from ppo_training import TrainingRecord, diagnose, reward_check

ROOT = Path(__file__).resolve().parents[1]


def main():
    """续训已保存的 50 位点 PPO，与旧策略、随机策略和 SciPy 定向调度比较。

    --additional-timesteps 是环境步数，--episodes 为各规模初态数。保存原文
    Table 3、回合统计和未对齐条件；不同维度的规划器结果不充作 PPO 泛化。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--checkpoint', type=Path, default=ROOT/'results/ppo-20261027/ppo_reference.zip')
    parser.add_argument('--additional-timesteps', type=int, default=65536)
    parser.add_argument('--episodes', type=int, default=1000)
    parser.add_argument('--stochastic-episodes', type=int, default=32)
    parser.add_argument('--sizes', type=int, nargs='+', default=[50, 60, 70, 80, 90, 100, 200, 300])
    args = parser.parse_args()
    if args.additional_timesteps < 0 or args.additional_timesteps % 32:
        parser.error('additional timesteps must be nonnegative and a multiple of 32')
    if args.episodes < 1 or not 0 <= args.stochastic_episodes <= args.episodes:
        parser.error('require episodes > 0 and 0 <= stochastic episodes <= episodes')
    if not set(args.sizes).issubset({50, 60, 70, 80, 90, 100, 200, 300}) or 50 not in args.sizes:
        parser.error('choose paper sizes and include 50 (checkpoint architecture)')
    output = args.output.parent
    output.mkdir(parents=True, exist_ok=True)
    if args.output.exists() or (output/'ppo_continued.zip').exists():
        parser.error('refusing to overwrite existing result or checkpoint')
    config_path = ROOT/'configs/ppo-paper-v1.json'
    paper = json.loads(config_path.read_text())
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    old = PPO.load(args.checkpoint, device='cpu')
    if old.observation_space.shape != (2, 50):
        parser.error('this continuation expects the existing 50-site checkpoint')
    prior_steps = old.num_timesteps
    train_env = Monitor(Rearrangement1D(), filename=str(output/'training.monitor.csv'))
    model = PPO.load(args.checkpoint, env=train_env, device='cpu')
    callback = TrainingRecord(output)
    start = time.perf_counter()
    if args.additional_timesteps:
        model.learn(total_timesteps=args.additional_timesteps, reset_num_timesteps=False, callback=callback)
    training_seconds = time.perf_counter()-start
    checkpoint = output/'ppo_continued.zip'
    model.save(checkpoint)
    model = PPO.load(checkpoint, device='cpu')
    print('Continuation saved and reloaded; evaluating held-out initial states.', flush=True)
    comparisons = []
    inputs50 = []
    for sites in args.sizes:
        rows = []
        for seed, state in seeded_inputs(sites, args.episodes):
            if sites == 50:
                inputs50.append((seed, state))
            plan = assignment_plan(state)
            success = plan['cost'] is not None
            moves = plan['cost'] or 0
            rows.append(dict(seed=seed, initial=''.join(map(str, state.tolist())),
                             status=plan['status'], success=success,
                             valid_moves=moves, steps=moves,
                             valid_action_fraction=1. if moves else None))
        report = next(r for r in paper['table_3'] if r['sites'] == sites)
        comparisons.append(dict(sites=sites, paper_table_3=report,
            method='SciPy directed assignment + adjacent scheduler (not author A*)',
            status_counts=dict(Counter(r['status'] for r in rows)), summary=summarize(rows), records=rows))
        print(f'Assignment {sites} sites: {sum(r["success"] for r in rows)}/{len(rows)} reachable', flush=True)
    policies = {}
    for name, policy_model in (('previous_ppo_deterministic', old), ('continued_ppo_deterministic', model)):
        rows = []
        policy_model.policy.set_training_mode(False)
        for seed, state in inputs50:
            result = evaluate_episode(state, lambda obs: policy_model.predict(obs, deterministic=True)[0], deterministic=True)
            result.update(seed=seed)
            rows.append(result)
        policies[name] = dict(summary=summarize(rows), records=rows,
                             initial_action_diagnostic=diagnose(policy_model, inputs50))
        print(f'{name}: {policies[name]["summary"]["successes"]}/{len(rows)} succeeded', flush=True)
    for name in ('uniform_random', 'continued_ppo_stochastic'):
        rows = []
        for seed, state in inputs50[:args.stochastic_episodes]:
            rng = np.random.default_rng(seed+100000)
            torch.manual_seed(seed+200000)
            if name == 'uniform_random':
                action_fn = lambda obs: rng.integers(50)
            else:
                action_fn = lambda obs: model.predict(obs, deterministic=False)[0]
            result = evaluate_episode(state, action_fn)
            result.update(seed=seed)
            rows.append(result)
        policies[name] = dict(summary=summarize(rows), records=rows)
        print(f'{name}: {policies[name]["summary"]["successes"]}/{len(rows)} succeeded', flush=True)
    data = dict(scope='Paper 1D protocol comparison; partial reference implementation, not a reproduced paper',
        paper=paper, paper_config_sha256=sha256(config_path),
        source_checkpoint=str(args.checkpoint.relative_to(ROOT)) if args.checkpoint.is_relative_to(ROOT) else args.checkpoint.name,
        source_checkpoint_sha256=sha256(args.checkpoint), checkpoint_sha256=sha256(checkpoint),
        previous_timesteps=prior_steps, additional_timesteps=args.additional_timesteps,
        actual_timesteps=model.num_timesteps, training_seconds=training_seconds,
        new_training_episodes=callback.episodes,
        continuation_note='Restored SB3 weights and Adam state; new environment trajectory and reseeded RNG, not bitwise uninterrupted training.',
        protocol=dict(sites_for_ppo=50, loading_probability=.6, roi_fraction=.4,
                      seeds=[19100, 19100+args.episodes-1], stochastic_episodes=args.stochastic_episodes,
                      deterministic_cycle_fast_forward=True, evaluation_mode='frozen BatchNorm running statistics'),
        reward_check=reward_check(), assignment_comparisons=comparisons, policy_comparisons=policies,
        remaining_differences=paper['unresolved']+[
            'Only 50-site PPO has been trained; the larger-size rows are conventional assignment baselines.',
            'Training budget is counted in environment steps and recorded completed episodes; it is not the paper 10000-episode run.',
            'No 2D hierarchical agent, RF waveform or physical apparatus validation.',
            'Our initial seeds are independent of the paper; assignment planning detects infeasible states instead of rolling them out.',
            'All-episode moves for infeasible assignment cases are zero, with successes reported separately; do not read their mean as successful route length.'
        ], paper_reproduced=False)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    print('1D comparison saved.', flush=True)


if __name__ == '__main__':
    main()
