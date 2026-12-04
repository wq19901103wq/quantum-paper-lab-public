"""定位 IU 零驱动：动作边界、随机执行、中途最佳时刻和两个单因素训练对照。

复用既有模型、完整传播轨迹、环境和 TRPO 配置。最终脉冲统一按原物理惩罚
重算；中途最大分数只作事后诊断，不改变训练奖励，也不代表学到了停止动作。
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from sb3_contrib import TRPO
from stable_baselines3.common.logger import configure
from threadpoolctl import threadpool_limits
import torch

from rydberg_control import Dynamics, RydbergEnv, replay
from run_rydberg_control import TRPO_CONFIG, TrainingHistory, make_model, rollout, write_json


def best_prefix(history, dt):
    """在已执行的 100 个段末取最高基态分数；不含 t=0，不另优化停止时间。"""
    index = int(np.argmax([row['basis_fidelity'] for row in history]))
    return dict(time_us=(index + 1) * dt, **history[index])


def action_trace(model, dynamics):
    """保存确定性均值动作以及幅度下界裁剪次数，区分动作裁剪与物理幅度裁剪。"""
    env = RydbergEnv('iu', dynamics)
    obs, _ = env.reset()
    rows = []
    for step in range(dynamics.p.intervals):
        with torch.no_grad():
            tensor, _ = model.policy.obs_to_tensor(obs)
            raw = model.policy.get_distribution(tensor).distribution.mean.cpu().numpy()[0]
        action = np.clip(raw, -1, 1)
        proposed = env.controls[:2] + dynamics.p.xi * action[:2]
        obs, _, _, _, info = env.step(action)
        rows.append(dict(step=step + 1, raw_mean=raw.tolist(),
                         proposed_amplitudes=proposed.tolist(), controls=info['controls']))
    return dict(raw_mean_min=np.min([r['raw_mean'] for r in rows], axis=0).tolist(),
                raw_mean_max=np.max([r['raw_mean'] for r in rows], axis=0).tolist(),
                amplitude_lower_clips=np.sum([np.array(r['proposed_amplitudes']) < 0 for r in rows], axis=0).tolist(),
                nonzero_amplitude_steps=int(sum(any(x > 1e-9 for x in r['controls'][:2]) for r in rows)),
                final=info['episode_metrics'], steps=rows)


def stochastic_rollouts(model, dynamics, episodes):
    """用同一组动作随机种子比较未训练和已训练策略；保留所有回合，不挑最好脉冲。"""
    rows, pulses = [], []
    for index in range(episodes):
        action_seed = 10000 + index
        torch.manual_seed(action_seed)
        pulse, result = rollout(dynamics, 'iu', lambda obs: model.predict(obs, deterministic=False)[0])
        rows.append(dict(action_seed=action_seed, **result))
        pulses.append(pulse.tolist())
    summary = {}
    for key in ('basis_fidelity', 'leakage', 'return_value'):
        values = np.array([row[key] for row in rows])
        summary[key] = dict(mean=float(values.mean()), std=float(values.std()),
                            min=float(values.min()), max=float(values.max()))
    return dict(summary=summary, episodes=rows, pulses=pulses)


def main():
    """沿用原始 128 回合预算，仅分别改变初始幅度或训练占据惩罚。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--baseline', type=Path,
                        default=Path(__file__).resolve().parents[1] / 'results/rydberg-iu-20261028')
    parser.add_argument('--steps', type=int, default=12800)
    parser.add_argument('--stochastic-episodes', type=int, default=32)
    args = parser.parse_args()
    if args.steps < 800 or args.steps % 800 or args.stochastic_episodes < 1:
        parser.error('steps must be a positive multiple of 800; stochastic episodes must be positive')
    artifact_dir = args.output.parent / 'artifacts'
    artifact_dir.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    started = time.perf_counter()
    dynamics = Dynamics()
    original = json.loads((args.baseline / 'metrics.json').read_text())
    source_hashes = {}

    def source(path):
        """记录本次实际读取的归档输入，避免仅靠相对路径识别基线。"""
        full = args.baseline / path
        source_hashes[str(path)] = hashlib.sha256(full.read_bytes()).hexdigest()
        return full

    source('metrics.json')
    prefixes, diagnostics, ablations = [], [], []
    for record in original['records']:
        name = f"{record['mode']}-seed{record['seed']}"
        history = json.loads(source(f'artifacts/{name}/replay.json').read_text())['exact']
        prefixes.append(dict(name=name, final=record['exact'], best=best_prefix(history, dynamics.p.dt)))
    for seed in (0, 1):
        untrained = make_model(RydbergEnv('iu', dynamics), seed)
        trained = TRPO.load(source(f'artifacts/iu-seed{seed}/policy.zip'), device='cpu')
        for stage, model in [('initial', untrained), ('final', trained)]:
            name = f'iu-seed{seed}-{stage}'
            trace = action_trace(model, dynamics)
            samples = stochastic_rollouts(model, dynamics, args.stochastic_episodes)
            write_json(artifact_dir / f'{name}-actions.json', trace)
            write_json(artifact_dir / f'{name}-stochastic.json', samples)
            diagnostics.append(dict(seed=seed, stage=stage,
                                    deterministic={k: v for k, v in trace.items() if k != 'steps'},
                                    stochastic=samples['summary']))
            print(json.dumps(dict(diagnostic=name, **diagnostics[-1])), flush=True)

    for label, env_kwargs in [('initial-amplitude-0.1', dict(initial_amplitude=.1)),
                               ('no-training-penalty', dict(penalty_scale=0.0))]:
        for seed in (0, 1):
            name = f'{label}-seed{seed}'
            destination = artifact_dir / name
            destination.mkdir()
            model = make_model(RydbergEnv('iu', dynamics, **env_kwargs), seed)
            model.set_logger(configure(str(destination), ['csv']))
            callback = TrainingHistory(dynamics, 'iu', 3200, **env_kwargs)
            model.learn(total_timesteps=args.steps, callback=callback)
            callback.evaluate()
            model.save(destination / 'policy.zip')
            pulse, training_objective = rollout(dynamics, 'iu',
                                                lambda obs: model.predict(obs, deterministic=True)[0], **env_kwargs)
            split, split_history = replay(dynamics, pulse)
            exact, exact_history = replay(dynamics, pulse, exact=True)
            write_json(destination / 'pulse.json', dict(units=['rad/us', 'rad/us', 'rad', 'rad'],
                                                       dt_us=dynamics.p.dt, controls=pulse.tolist()))
            write_json(destination / 'history.json', dict(episodes=callback.episodes, evaluations=callback.evaluations))
            write_json(destination / 'replay.json', dict(split=split_history, exact=exact_history))
            record = dict(name=name, seed=seed, env_kwargs=env_kwargs, training_steps=model.num_timesteps,
                          updates=model._n_updates, training_episodes=len(callback.episodes),
                          training_objective=training_objective, split=split, exact=exact,
                          best_prefix=best_prefix(exact_history, dynamics.p.dt),
                          basis_fidelity_error=abs(split['basis_fidelity'] - exact['basis_fidelity']),
                          penalty_error=abs(split['penalty'] - exact['penalty']))
            ablations.append(record)
            print(json.dumps(dict(completed=name, **record)), flush=True)
    write_json(args.output, dict(
        scope='IU failure diagnostics and two short single-factor ablations; not a paper reproduction.',
        paper='https://arxiv.org/html/2605.04628v1', paper_reproduced=False,
        baseline='rydberg-iu-20261028', baseline_sha256=source_hashes,
        parameters=asdict(dynamics.p), trpo=TRPO_CONFIG, seeds=[0, 1],
        training_steps_per_run=args.steps, stochastic_episodes_per_policy=args.stochastic_episodes,
        notes=['Only initial amplitude or training penalty changes in each ablation.',
               'Exact final results always use original physical penalty, including penalty_scale=0 training.',
               'Prefix maximum is posthoc, not a learned cutoff; original Table 1 uses optimal truncated duration.',
               'Stochastic samples use training propagator and include all episodes; no best-policy selection.',
               'Initial model is reconstructed with archived architecture, config and seed, not retrained.',
               'Two seeds and 128 episodes cannot establish long-budget convergence or universal causality.'],
        baseline_prefixes=prefixes, policy_diagnostics=diagnostics, ablations=ablations,
        elapsed_seconds=time.perf_counter() - started))


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
