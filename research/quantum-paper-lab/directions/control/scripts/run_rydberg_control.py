"""运行里德堡 IU/TU TRPO 小规模配对对照，保存策略、训练曲线与固定脉冲。

复用 SB3-Contrib 的 TRPO，不重写强化学习算法。默认两种子，每组 128 回合；
只评估最终确定性策略，没有最好检查点选择。每个最终脉冲还用完整 Lindblad
生成元重新传播，报告训练近似的偏差。它是参考实现，不是论文 25,000 epoch 复现。
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import time

import matplotlib.pyplot as plt
import numpy as np
from sb3_contrib import TRPO
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.logger import configure
from threadpoolctl import threadpool_limits
import torch

from rydberg_control import Dynamics, Parameters, RydbergEnv, replay


TRPO_CONFIG = dict(n_steps=800, batch_size=200, learning_rate=1e-3, gamma=1.0,
                   gae_lambda=1.0, cg_max_steps=15, cg_damping=.1,
                   line_search_shrinking_factor=.8, line_search_max_iter=10,
                   n_critic_updates=10, normalize_advantage=True, target_kl=.01,
                   sub_sampling_factor=1)


def make_model(env, seed, log_std_init=0.0, model_class=TRPO):
    """共用 TRPO 设置；可传入保真度保护子类，原入口仍直接使用 TRPO。"""
    return model_class('MlpPolicy', env, seed=seed, device='cpu', verbose=0,
                policy_kwargs=dict(net_arch=dict(pi=[156, 48, 16], vf=[156, 48, 16]),
                                   activation_fn=torch.nn.Tanh, log_std_init=log_std_init),
                **TRPO_CONFIG)


def write_json(path, value):
    """保存标准 JSON，拒绝覆盖与非有限数字。"""
    with path.open('x') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def rollout(dynamics, mode, action_function, **env_kwargs):
    """执行完整 100 段；返回固定脉冲和回合结果，默认仍为零初值及原惩罚。"""
    env = RydbergEnv(mode, dynamics, **env_kwargs)
    observation, _ = env.reset()
    pulse = []
    for _ in range(dynamics.p.intervals):
        observation, _, _, _, info = env.step(action_function(observation))
        pulse.append(info['controls'])
    return np.array(pulse), info['episode_metrics']


class TrainingHistory(BaseCallback):
    """记录每个训练回合；按固定间隔评估当前策略，但不据此挑选策略。"""

    def __init__(self, dynamics, mode, interval, **env_kwargs):
        """interval 的单位为环境步，必须与 rollout 长度相容。"""
        super().__init__()
        self.dynamics = dynamics
        self.mode = mode
        self.interval = interval
        self.env_kwargs = env_kwargs
        self.episodes = []
        self.evaluations = []

    def evaluate(self):
        """评估确定性均值动作，保存此时步数及已完成更新次数。"""
        _, metrics = rollout(self.dynamics, self.mode,
                             lambda obs: self.model.predict(obs, deterministic=True)[0], **self.env_kwargs)
        record = dict(steps=self.model.num_timesteps, updates=self.model._n_updates, **metrics)
        self.evaluations.append(record)
        print(json.dumps(dict(mode=self.mode, checkpoint=record)), flush=True)

    def _on_rollout_start(self):
        """在策略更新完成后的 rollout 起点进行评估，也记录未训练策略。"""
        if self.model.num_timesteps % self.interval == 0:
            self.evaluate()

    def _on_step(self):
        """读取环境终止时的原始奖励与布居，不改变训练数据。"""
        for info in self.locals['infos']:
            if 'episode_metrics' in info:
                self.episodes.append(dict(steps=self.num_timesteps, **info['episode_metrics']))
        return True


def plot_results(output, histories, records, fixed_baselines):
    """保存可分享的训练曲线与最终脉冲图；坐标明确区分奖励和保真度。"""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for name, history in histories.items():
        evaluations = history['evaluations']
        x = [r['steps'] / 100 for r in evaluations]
        axes[0].plot(x, [r['basis_fidelity'] for r in evaluations], marker='o', label=name)
        axes[1].plot(x, [r['return_value'] for r in evaluations], marker='o', label=name)
    axes[0].axhline(fixed_baselines['zero_drive']['exact']['basis_fidelity'], color='gray', ls=':', label='zero drive')
    for ax, title in zip(axes, ['Computational-basis fidelity', 'Deterministic episode return']):
        ax.set(xlabel='Training episodes (100 steps each)', ylabel=title)
        ax.grid(alpha=.25)
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / 'training-curves.png', dpi=160)
    plt.close(fig)

    fig, axes = plt.subplots(len(records), 2, figsize=(11, 2.2 * len(records)), squeeze=False)
    for row, record in enumerate(records):
        pulse = np.array(json.loads((output / record['pulse_path']).read_text())['controls'])
        t = np.arange(len(pulse)) * .004
        for i, label in enumerate(['control', 'target']):
            axes[row, 0].step(t, pulse[:, i] / (2 * np.pi), where='post', label=label)
            axes[row, 1].step(t, pulse[:, i + 2] / np.pi, where='post', label=label)
        axes[row, 0].set(ylabel=f"{record['mode']} seed {record['seed']}\nAmplitude (MHz)")
        axes[row, 1].set(ylabel='Phase / pi')
        for ax in axes[row]:
            ax.grid(alpha=.25)
            ax.set(xlabel='Time (us)', xlim=(0, .4))
    axes[0, 0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(output / 'final-pulses.png', dpi=160)
    plt.close(fig)


def main():
    """相同物理模型和训练预算下比较 IU/TU；所有种子与失败表现均保留。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--steps', type=int, default=12800)
    parser.add_argument('--seeds', type=int, nargs='+', default=[0, 1])
    parser.add_argument('--substeps', type=int, default=16)
    args = parser.parse_args()
    if args.steps < 800 or args.steps % 800:
        parser.error('--steps must be a positive multiple of 800')
    if args.substeps < 1:
        parser.error('--substeps must be positive')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    artifact_dir = args.output.parent / 'artifacts'
    artifact_dir.mkdir(exist_ok=False)
    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dynamics = Dynamics(Parameters(substeps=args.substeps))
    configuration = TRPO_CONFIG
    histories, records, random_baselines, fixed_baselines = {}, [], {}, {}
    for mode in ('iu', 'tu'):
        samples = []
        for seed in range(8):
            rng = np.random.default_rng(seed)
            _, result = rollout(dynamics, mode, lambda obs: rng.normal(size=4))
            samples.append(dict(seed=seed, **result))
        random_baselines[mode] = samples
        for seed in args.seeds:
            name = f'{mode}-seed{seed}'
            destination = artifact_dir / name
            destination.mkdir()
            env = RydbergEnv(mode, dynamics)
            model = make_model(env, seed)
            model.set_logger(configure(str(destination), ['csv']))
            callback = TrainingHistory(dynamics, mode, 3200)
            train_started = time.perf_counter()
            model.learn(total_timesteps=args.steps, callback=callback)
            training_seconds = time.perf_counter() - train_started
            callback.evaluate()
            model.save(destination / 'policy.zip')
            pulse, _ = rollout(dynamics, mode, lambda obs: model.predict(obs, deterministic=True)[0])
            split, split_history = replay(dynamics, pulse)
            exact, exact_history = replay(dynamics, pulse, exact=True)
            pulse_path = f'artifacts/{name}/pulse.json'
            write_json(args.output.parent / pulse_path,
                       dict(units=['rad/us', 'rad/us', 'rad', 'rad'], dt_us=dynamics.p.dt, controls=pulse.tolist()))
            history = dict(episodes=callback.episodes, evaluations=callback.evaluations)
            histories[name] = history
            write_json(destination / 'history.json', history)
            write_json(destination / 'replay.json', dict(split=split_history, exact=exact_history))
            record = dict(mode=mode, seed=seed, training_steps=model.num_timesteps,
                          training_episodes=len(callback.episodes), updates=model._n_updates,
                          training_seconds=training_seconds, split=split, exact=exact,
                          basis_fidelity_error=abs(split['basis_fidelity'] - exact['basis_fidelity']),
                          penalty_error=abs(split['penalty'] - exact['penalty']), pulse_path=pulse_path)
            records.append(record)
            print(json.dumps(dict(completed=name, **record)), flush=True)
    for name, normalized in [('zero_drive', [0, 0, 0, 0]), ('constant_half_amplitude', [.5, .5, 0, 0])]:
        pulse = np.tile(np.array(normalized) * dynamics.p.scale, (dynamics.p.intervals, 1))
        split, _ = replay(dynamics, pulse)
        exact, _ = replay(dynamics, pulse, exact=True)
        fixed_baselines[name] = dict(split=split, exact=exact)
    plot_results(args.output.parent, histories, records, fixed_baselines)
    summary = []
    for mode in ('iu', 'tu'):
        selected = [r for r in records if r['mode'] == mode]
        summary.append(dict(mode=mode, seeds=len(selected),
                            basis_fidelity_mean=float(np.mean([r['exact']['basis_fidelity'] for r in selected])),
                            basis_fidelity_min=float(min(r['exact']['basis_fidelity'] for r in selected)),
                            basis_fidelity_max=float(max(r['exact']['basis_fidelity'] for r in selected))))
    write_json(args.output, dict(
        scope='Independent four-level CNOT reference; small TRPO IU/TU comparison, not a paper reproduction.',
        paper='https://arxiv.org/html/2605.04628v1', paper_reproduced=False,
        parameters=asdict(dynamics.p), trpo=configuration, seeds=args.seeds,
        training_steps_per_run=args.steps, architecture=[156, 48, 16], activation='tanh',
        local_choices=['zero initial controls', 'normalized controls in observation',
                       'Gaussian action clipped to [-1,1]', 'IU amplitude clipping and phase wrapping',
                       'fixed T; no Stop action or best-time selection', 'last deterministic policy only',
                       'four basis states propagated; six superposition probes replay the same fixed pulse',
                       'population counts sum both atoms; no thermal motion or hardware model'],
        solver=dict(training='Strang splitting: exact dissipative half steps and unitary steps',
                    final='expm_multiply of augmented full Lindblad generator',
                    substeps=args.substeps, leakage_renormalized=False),
        records=records, summary=summary, random_baselines=random_baselines,
        fixed_baselines=fixed_baselines, elapsed_seconds=time.perf_counter() - started))
    print(json.dumps(dict(summary=summary, elapsed_seconds=time.perf_counter() - started)), flush=True)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
