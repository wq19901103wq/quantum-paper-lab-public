"""拆解 IU 初始回报与策略梯度，并只改变初始探索标准差进行两种子短训练。

原始 128 回合结果直接读取归档；仅重建每种子的首批 800 步及一次更新，
用原始回合逐项比较重建是否一致。新对照仍用原奖励、128 回合和最终策略。
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from stable_baselines3.common.logger import configure
from threadpoolctl import threadpool_limits
import torch

from rydberg_control import Dynamics, RydbergEnv, replay
from run_rydberg_control import TRPO_CONFIG, TrainingHistory, make_model, rollout, write_json
from run_rydberg_diagnostics import action_trace


def return_parts(rewards, terminal_rewards, values, horizon=100):
    """gamma=lambda=1 且批次含完整回合时，优势=末端收益-剩余惩罚-V。

    terminal_rewards 仅在各回合最后一步非零；在同一标准差下分别中心化，
    三部分梯度之和才等于实际标准化优势的梯度，不能分别标准化。
    """
    def remaining(x):
        episodes = np.asarray(x).reshape(-1, horizon)
        return np.flip(np.cumsum(np.flip(episodes, axis=1), axis=1), axis=1).ravel().copy()
    return dict(terminal=remaining(terminal_rewards),
                negative_penalty=remaining(rewards - terminal_rewards),
                negative_value=-np.asarray(values))


class FirstBatchHistory(TrainingHistory):
    """记录首批更新前的回报分量、原始动作和梯度，不采样额外随机数。"""

    def __init__(self, dynamics, destination):
        super().__init__(dynamics, 'iu', 3200)
        self.destination = destination
        self.terminal_rewards = []
        self.first_batch = None

    def _on_step(self):
        super()._on_step()
        if self.num_timesteps <= self.model.n_steps:
            info = self.locals['infos'][0]
            terminal = 'episode_metrics' in info
            self.terminal_rewards.append(-np.log10(max(1 - info['basis_fidelity'], 1e-12)) if terminal else 0.)
        return True

    def _on_rollout_end(self):
        if self.first_batch is not None:
            return
        buf = self.model.rollout_buffer
        obs = torch.as_tensor(buf.observations[:, 0], device=self.model.device)
        actions = torch.as_tensor(buf.actions[:, 0], device=self.model.device)
        advantages = torch.as_tensor(buf.advantages[:, 0], device=self.model.device)
        parts = return_parts(buf.rewards[:, 0].astype(float), np.array(self.terminal_rewards),
                             buf.values[:, 0].astype(float), self.dynamics.p.intervals)
        mismatch = float(np.max(np.abs(sum(parts.values()) - buf.advantages[:, 0])))
        if mismatch > 1e-5:
            raise RuntimeError(f'Cannot decompose this rollout: advantage mismatch {mismatch}')
        policy = self.model.policy
        distribution = policy.get_distribution(obs)
        ratio = torch.exp(distribution.log_prob(actions) - torch.as_tensor(buf.log_probs[:, 0]))
        named = [(name, parameter) for name, parameter in policy.named_parameters() if 'value' not in name]
        gradients, details = {}, {}
        scale = advantages.std() + 1e-8
        for label, component in {**parts, 'total': buf.advantages[:, 0]}.items():
            weights = torch.as_tensor(component, dtype=torch.float32)
            objective = (((weights - weights.mean()) / scale) * ratio).mean()
            grads = torch.autograd.grad(objective, [p for _, p in named], retain_graph=True, allow_unused=True)
            grads = [torch.zeros_like(p) if g is None else g for (_, p), g in zip(named, grads)]
            vector = torch.cat([g.flatten() for g in grads]).detach().cpu().numpy()
            gradients[label] = vector
            details[label] = dict(norm=float(np.linalg.norm(vector)),
                action_bias_gradient=next(g.detach().cpu().tolist() for (n, _), g in zip(named, grads) if n == 'action_net.bias'))
        total = gradients['total']
        for label, vector in gradients.items():
            details[label]['cosine_with_total'] = float(vector @ total / (np.linalg.norm(vector) * np.linalg.norm(total)))
        raw = actions.cpu().numpy()
        proposed = buf.observations[:, 0, -4:-2] + self.dynamics.p.xi * np.clip(raw[:, :2], -1, 1)
        self.batch_observations = obs
        self.mean_before = distribution.distribution.mean.detach().cpu().numpy()
        self.first_batch = dict(steps=self.model.num_timesteps, episodes=len(self.episodes),
            initial_std=policy.log_std.detach().exp().tolist(),
            action_clips_per_dimension=np.sum(np.abs(raw) > 1, axis=0).tolist(),
            amplitude_lower_clips=np.sum(proposed < 0, axis=0).tolist(),
            advantage_decomposition_max_error=mismatch,
            gradient_sum_max_error=float(np.max(np.abs(sum(gradients[k] for k in parts) - total))),
            gradients=details, mean_action_before=self.mean_before.mean(0).tolist())
        np.savez_compressed(self.destination / 'first-batch.npz', observations=buf.observations[:, 0],
            actions=raw, rewards=buf.rewards[:, 0], values=buf.values[:, 0], advantages=buf.advantages[:, 0],
            terminal_rewards=self.terminal_rewards, **parts)

    def record_first_update(self):
        """记录实际 TRPO 更新后的均值变化；分量梯度本身不是自然梯度步。"""
        if self.first_batch is not None and 'mean_action_after' not in self.first_batch:
            with torch.no_grad():
                after = self.model.policy.get_distribution(self.batch_observations).distribution.mean.cpu().numpy()
            self.first_batch.update(mean_action_after=after.mean(0).tolist(),
                mean_action_change=(after - self.mean_before).mean(0).tolist())

    def _on_rollout_start(self):
        self.record_first_update()
        super()._on_rollout_start()

    def _on_training_end(self):
        self.record_first_update()
        write_json(self.destination / 'first-batch.json', self.first_batch)


def summarize(rows):
    """从已有末端分数和原回报恢复总惩罚，不重新传播旧脉冲。"""
    terminal = np.array([-np.log10(max(1-r['basis_fidelity'], 1e-12)) for r in rows])
    returns = np.array([r['return_value'] for r in rows])
    return dict(episodes=len(rows), terminal_mean=float(terminal.mean()),
                penalty_mean=float((terminal-returns).mean()), return_mean=float(returns.mean()),
                max_return=float(returns.max()), beats_zero=int(sum(returns > np.log10(2))),
                max_basis_fidelity=max(r['basis_fidelity'] for r in rows))


def main():
    """首批重建 + 初始 std=.3 单因素对照；不改变原始比较标准。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    artifacts = args.output.parent / 'artifacts'
    artifacts.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parents[1]
    source_hashes = {}

    def read_source(path):
        full = root / path
        source_hashes[path] = hashlib.sha256(full.read_bytes()).hexdigest()
        return json.loads(full.read_text())

    started = time.perf_counter()
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    dynamics = Dynamics()
    archived, records = [], []
    baseline = read_source('results/rydberg-iu-20261028/metrics.json')
    for seed in (0, 1):
        history = read_source(f'results/rydberg-iu-20261028/artifacts/iu-seed{seed}/history.json')
        initial = read_source(f'results/rydberg-diagnostics-20261028/artifacts/iu-seed{seed}-initial-stochastic.json')
        archived.append(dict(seed=seed, training=summarize(history['episodes']), initial_samples=summarize(initial['episodes']),
            final=next(r['exact'] for r in baseline['records'] if r['mode']=='iu' and r['seed']==seed)))
        for std, steps in [(1., 800), (.3, 12800)]:
            name = f'std{std:g}-seed{seed}'
            destination = artifacts / name
            destination.mkdir()
            model = make_model(RydbergEnv('iu', dynamics), seed, log_std_init=float(np.log(std)))
            model.set_logger(configure(str(destination), ['csv']))
            callback = FirstBatchHistory(dynamics, destination)
            model.learn(total_timesteps=steps, callback=callback)
            callback.evaluate()
            write_json(destination / 'history.json', dict(episodes=callback.episodes, evaluations=callback.evaluations))
            record = dict(name=name, seed=seed, initial_std=std, training_steps=steps, updates=model._n_updates,
                first_batch=callback.first_batch, training=summarize(callback.episodes))
            if std == 1.:
                record['archive_first_eight_max_error'] = max(abs(a[k]-b[k]) for a,b in zip(callback.episodes, history['episodes'][:8])
                    for k in ('basis_fidelity', 'return_value', 'leakage'))
                if record['archive_first_eight_max_error'] > 1e-7:
                    raise RuntimeError('Reconstructed initial batch differs from archive')
            else:
                model.save(destination / 'policy.zip')
                pulse, _ = rollout(dynamics, 'iu', lambda obs: model.predict(obs, deterministic=True)[0])
                split, sh = replay(dynamics, pulse)
                exact, eh = replay(dynamics, pulse, exact=True)
                write_json(destination / 'pulse.json', dict(controls=pulse.tolist(), dt_us=dynamics.p.dt,
                    units=['rad/us', 'rad/us', 'rad', 'rad']))
                write_json(destination / 'replay.json', dict(split=sh, exact=eh))
                trace = action_trace(model, dynamics)
                write_json(destination / 'actions.json', trace)
                record.update(split=split, exact=exact, final_std=model.policy.log_std.detach().exp().tolist(),
                    amplitude_lower_clips=trace['amplitude_lower_clips'],
                    basis_fidelity_error=abs(split['basis_fidelity']-exact['basis_fidelity']),
                    penalty_error=abs(split['penalty']-exact['penalty']))
            records.append(record)
            print(json.dumps(dict(completed=name, **record)), flush=True)
    write_json(args.output, dict(paper_reproduced=False, parameters=asdict(dynamics.p), trpo=TRPO_CONFIG,
        scope='IU first-batch gradient decomposition and initial Gaussian std 0.3 ablation.',
        seeds=[0,1], training_steps_per_ablation=12800, baseline_diagnostic_steps_per_seed=800,
        baseline_sha256=source_hashes, archived=archived, records=records,
        notes=['Only initial log_std changes; it remains trainable. Original physical model and rewards remain.',
               '128-episode baseline reused; 8 episodes plus one update reconstructed only for diagnostics.',
               'Gradient components share total advantage normalization; these are surrogate gradients, not natural-gradient steps.',
               'Only first-batch gradients are analyzed. Two seeds cannot establish universal causality.',
               'Final deterministic policy, fixed duration and original full-Lindblad scoring; no best-checkpoint selection.'],
        elapsed_seconds=time.perf_counter()-started))


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        main()
